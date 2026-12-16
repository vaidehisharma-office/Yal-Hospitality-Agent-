
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from yal_agent.rag.rag_pipeline import RAGPipeline
from yal_agent.rag.answer_generator import AnswerGenerator


class RAGEvaluator:
    """Evaluates retrieval, evidence verification and RAG behaviour."""

    VALID_BEHAVIORS = {
        "retrieve_answer",
        "no_answer",
        "retrieve_or_clarify",
        "retrieve_multiple_documents",
        "retrieve_multiple_chunks",
    }

    def __init__(self, test_file: str | None = None):
        project_root = Path(__file__).resolve().parents[2]

        self.test_file = (
            Path(test_file)
            if test_file
            else project_root / "data" / "rag_evaluation" / "rag_test_cases.jsonl"
        )

        self.results_file = (
            project_root
            / "data"
            / "rag_evaluation"
            / "evaluation_results.json"
        )

        self.pipeline = RAGPipeline()
        self.answer_generator = AnswerGenerator()

    def load_test_cases(self) -> list[dict[str, Any]]:
        if not self.test_file.exists():
            raise FileNotFoundError(
                f"Test dataset not found: {self.test_file}"
            )

        cases = []
        seen_ids = set()

        required_fields = {
            "id",
            "category",
            "question",
            "expected_document_ids",
            "expected_behavior",
        }

        with self.test_file.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                if not line.strip():
                    continue

                case = json.loads(line)

                missing = required_fields - case.keys()
                if missing:
                    raise ValueError(
                        f"Missing fields on line {line_number}: {missing}"
                    )

                if case["id"] in seen_ids:
                    raise ValueError(f"Duplicate test ID: {case['id']}")

                if case["expected_behavior"] not in self.VALID_BEHAVIORS:
                    raise ValueError(
                        f"Invalid expected behavior on line {line_number}"
                    )

                if not isinstance(case["expected_document_ids"], list):
                    raise ValueError(
                        f"Expected document IDs must be a list "
                        f"on line {line_number}"
                    )

                if not case["question"].strip():
                    raise ValueError(
                        f"Empty question on line {line_number}"
                    )

                seen_ids.add(case["id"])
                cases.append(case)

        if not cases:
            raise ValueError("The evaluation dataset is empty.")

        return cases

    def evaluate_case(
        self,
        case: dict[str, Any],
    ) -> dict[str, Any]:

        question = case["question"]
        behavior = case["expected_behavior"]

        result = {
            "id": case["id"],
            "category": case["category"],
            "question": question,
            "expected_behavior": behavior,
            "expected_document_ids": case["expected_document_ids"],
            "retrieved_document_ids": [],
            "matched_document_ids": [],
            "retrieved_chunks": 0,
            "expected_doc_recall": None,
            "retrieved_doc_precision": None,
            "retrieval_passed": None,
            "behavior_passed": None,
            "evidence_status": "not_evaluated",
            "evidence_passed": None,
            "verified_context_released": False,
            "error": None,
        }

        try:
            rag_result = self.pipeline.retrieve_with_evidence(question)

            chunks = rag_result["chunks"]
            evidence = rag_result["evidence"]
            context = rag_result["context"]

            expected_ids = set(case["expected_document_ids"])

            retrieved_ids = {
                chunk["document_id"]
                for chunk in chunks
                if chunk.get("document_id")
            }

            matched_ids = expected_ids.intersection(retrieved_ids)

            result.update({
                "retrieved_document_ids": sorted(retrieved_ids),
                "matched_document_ids": sorted(matched_ids),
                "retrieved_chunks": len(chunks),
                "evidence_status": evidence.get("status", "unknown"),
                "verified_context_released": bool(context),
                "evidence_reason": evidence.get("reason"),
                "evidence_quote": evidence.get("evidence_quote", ""),
            })

            if expected_ids:
                result["expected_doc_recall"] = round(
                    len(matched_ids) / len(expected_ids), 4
                )

                result["retrieved_doc_precision"] = (
                    round(len(matched_ids) / len(retrieved_ids), 4)
                    if retrieved_ids else 0.0
                )

                result["retrieval_passed"] = (
                    expected_ids.issubset(retrieved_ids)
                )

            # Measure expected behaviour separately.
            if behavior == "retrieve_answer":
                passed = (
                    evidence.get("status") in {"supported", "partial"}
                    and evidence.get("can_answer") is True
                    and bool(context)
                )

                result["behavior_passed"] = passed
                result["evidence_passed"] = passed

            elif behavior == "no_answer":
                passed = not evidence.get("can_answer", False)

                result["behavior_passed"] = passed
                result["evidence_passed"] = passed
                result["retrieval_passed"] = passed

            elif behavior == "retrieve_or_clarify":
                clarification_result = (
                    self.answer_generator.generate_from_rag(
                        question,
                        self.pipeline,
                    )
                )

                clarification_passed = (
                    evidence.get("status") == "clarification_required"
                    and evidence.get("can_answer") is False
                    and clarification_result.get(
                        "clarification_required"
                    ) is True
                    and bool(
                        clarification_result.get("answer", "").strip()
                    )
                    and not context
                )

                result["behavior_passed"] = clarification_passed

                result["evidence_passed"] = (
                    evidence.get("status") == "clarification_required"
                    and evidence.get("can_answer") is False
                    and not context
                )

                result["clarification_required"] = (
                    clarification_result.get("clarification_required")
                )

                result["clarification_answer"] = (
                    clarification_result.get("answer")
                )

            elif behavior == "retrieve_multiple_documents":
                passed = (
                    expected_ids.issubset(retrieved_ids)
                    and len(expected_ids) > 1
                    and bool(context)
                )

                result["behavior_passed"] = passed

            elif behavior == "retrieve_multiple_chunks":
                matching_chunks = [
                    chunk for chunk in chunks
                    if chunk.get("document_id") in expected_ids
                ]

                passed = (
                    bool(expected_ids)
                    and len(matching_chunks) >= 2
                    and bool(context)
                )

                result["matching_expected_chunks"] = len(matching_chunks)
                result["behavior_passed"] = passed

        except Exception as exc:
            result["error"] = f"{type(exc).__name__}: {exc}"

        return result

    @staticmethod
    def _rate(passed: int, evaluated: int) -> float | None:
        if evaluated == 0:
            return None

        return round(passed / evaluated, 4)

    def run(self) -> dict[str, Any]:
        cases = self.load_test_cases()

        print("Initializing hybrid RAG pipeline...")
        pipeline_stats = self.pipeline.initialize()

        print("Pipeline initialized:", pipeline_stats)
        print(f"\nRunning {len(cases)} evaluation cases...\n")

        results = []
        category_results = defaultdict(list)
        behavior_results = defaultdict(list)

        for index, case in enumerate(cases, start=1):
            result = self.evaluate_case(case)
            results.append(result)

            category_results[result["category"]].append(result)
            behavior_results[result["expected_behavior"]].append(result)

            if result["error"]:
                label = "ERROR"
            elif result["behavior_passed"] is None:
                label = "NOT EVALUATED"
            else:
                label = "PASS" if result["behavior_passed"] else "FAIL"

            print(
                f"[{index}/{len(cases)}] {label} | "
                f"{result['id']} ({result['category']})"
            )

            if result["error"]:
                print("   ", result["error"])

        successful_executions = sum(
            result["error"] is None for result in results
        )

        evaluated_behaviors = [
            result for result in results
            if result["behavior_passed"] is not None
            and result["error"] is None
        ]

        behavior_passed = sum(
            result["behavior_passed"] is True
            for result in evaluated_behaviors
        )

        evaluated_retrieval = [
            result for result in results
            if result["retrieval_passed"] is not None
            and result["error"] is None
        ]

        retrieval_passed = sum(
            result["retrieval_passed"] is True
            for result in evaluated_retrieval
        )

        evaluated_evidence = [
            result for result in results
            if result["evidence_passed"] is not None
            and result["error"] is None
        ]

        evidence_passed = sum(
            result["evidence_passed"] is True
            for result in evaluated_evidence
        )

        recall_values = [
            result["expected_doc_recall"]
            for result in results
            if result["expected_doc_recall"] is not None
            and result["error"] is None
        ]

        precision_values = [
            result["retrieved_doc_precision"]
            for result in results
            if result["retrieved_doc_precision"] is not None
            and result["error"] is None
        ]

        category_summary = {}

        for category, category_cases in category_results.items():
            evaluated = [
                item for item in category_cases
                if item["behavior_passed"] is not None
                and item["error"] is None
            ]

            category_summary[category] = {
                "total": len(category_cases),
                "evaluated": len(evaluated),
                "passed": sum(
                    item["behavior_passed"] is True
                    for item in evaluated
                ),
                "failed": sum(
                    item["behavior_passed"] is False
                    for item in evaluated
                ),
            }

        behavior_summary = {}

        for behavior, behavior_cases in behavior_results.items():
            evaluated = [
                item for item in behavior_cases
                if item["behavior_passed"] is not None
                and item["error"] is None
            ]

            behavior_summary[behavior] = {
                "total": len(behavior_cases),
                "evaluated": len(evaluated),
                "passed": sum(
                    item["behavior_passed"] is True
                    for item in evaluated
                ),
                "failed": sum(
                    item["behavior_passed"] is False
                    for item in evaluated
                ),
                "not_evaluated": (
                    len(behavior_cases) - len(evaluated)
                ),
            }

        summary = {
            "total_test_cases": len(results),
            "successful_executions": successful_executions,
            "execution_errors": len(results) - successful_executions,
            "execution_success_rate": self._rate(
                successful_executions, len(results)
            ),
            "retrieval_cases_evaluated": len(evaluated_retrieval),
            "retrieval_passed": retrieval_passed,
            "retrieval_failed": (
                len(evaluated_retrieval) - retrieval_passed
            ),
            "retrieval_pass_rate": self._rate(
                retrieval_passed, len(evaluated_retrieval)
            ),
            "evidence_cases_evaluated": len(evaluated_evidence),
            "evidence_passed": evidence_passed,
            "evidence_failed": (
                len(evaluated_evidence) - evidence_passed
            ),
            "evidence_pass_rate": self._rate(
                evidence_passed, len(evaluated_evidence)
            ),
            "behavior_cases_evaluated": len(evaluated_behaviors),
            "behavior_passed": behavior_passed,
            "behavior_failed": (
                len(evaluated_behaviors) - behavior_passed
            ),
            "behavior_pass_rate": self._rate(
                behavior_passed, len(evaluated_behaviors)
            ),
            "mean_expected_document_recall": (
                round(sum(recall_values) / len(recall_values), 4)
                if recall_values else None
            ),
            "mean_retrieved_document_precision": (
                round(sum(precision_values) / len(precision_values), 4)
                if precision_values else None
            ),
            "category_summary": category_summary,
            "behavior_summary": behavior_summary,
        }

        report = {
            "pipeline_stats": pipeline_stats,
            "summary": summary,
            "results": results,
        }

        self.results_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with self.results_file.open("w", encoding="utf-8") as file:
            json.dump(report, file, indent=4, ensure_ascii=False)

        print("\n" + "=" * 55)
        print("HYBRID RAG EVALUATION SUMMARY")
        print("=" * 55)

        for key, value in summary.items():
            if key not in {"category_summary", "behavior_summary"}:
                print(f"{key}: {value}")

        print("\nCATEGORY RESULTS:")
        for category, values in category_summary.items():
            print(category, values)

        print("\nBEHAVIOUR RESULTS:")
        for behavior, values in behavior_summary.items():
            print(behavior, values)

        print("\nDetailed report saved to:", self.results_file)

        return report


if __name__ == "__main__":
    evaluator = RAGEvaluator()
    evaluator.run()
