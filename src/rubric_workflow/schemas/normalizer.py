from __future__ import annotations

from rubric_workflow.schemas import SolutionSubmission, SolutionPackage


class SubmissionNormalizer:
    def normalize(self, submission: SolutionSubmission) -> SolutionPackage:
        return submission.solution_package
