"""File-backed example for .beaker/beaker_integration.py.

Set extra.input_dir to the setup input directory. Relative paths start at the
project containing .beaker.
"""

import shutil
from collections.abc import AsyncIterator
from pathlib import Path

from beaker import (
    Case,
    CaseFile,
    CaseResult,
    CaseScore,
    Check,
    Integration,
    JsonValue,
    RunSetup,
    RolloutRuntime,
    SetupRuntime,
    repository,
)
from pydantic import BaseModel


class Row(BaseModel):
    id: str
    input: str
    expected: str


class Setup(RunSetup[Row]):
    row_model = Row

    async def load_cases(
        self, row: Row, *, runtime: SetupRuntime
    ) -> AsyncIterator[Case]:
        project_dir = Path(__file__).resolve().parents[1]
        input_dir = (project_dir / str(runtime.config["input_dir"])).resolve()
        source = (input_dir / row.input).resolve()
        if Path(row.input).name != row.input or source.parent != input_dir:
            raise ValueError("Expected a file name inside input_dir")
        staged = runtime.case_files_dir(row.id) / row.input
        shutil.copyfile(source, staged)
        yield Case(
            id=row.id,
            input=row.input,
            expected=row.expected,
            files=(CaseFile(row.input, staged),),
        )


async def run_case(*, case_input: JsonValue, runtime: RolloutRuntime) -> CaseResult:
    # TODO(beaker): import and call the candidate application's actual entrypoint.
    if not isinstance(case_input, str):
        raise TypeError("Expected the staged input file name")
    content = (runtime.case_files_dir / case_input).read_text(encoding="utf-8")
    return CaseResult(output=content, output_kind="value")


async def score_case(
    *, case: Case, result: CaseResult, case_files_dir: Path
) -> CaseScore:
    # TODO(beaker): use the task's agreed metric; exact match is illustrative.
    exact = float(result.output == case.expected)
    return CaseScore(
        objective=exact,
        field_scores={"exact": exact},
        checks=(
            Check(
                name="Answer matches expected",
                verdict="pass" if exact else "fail",
                expected=case.expected,
                predicted=result.output,
            ),
        ),
    )


integration = Integration(
    targets=repository(), run_setup=Setup, run_case=run_case, score_case=score_case
)
