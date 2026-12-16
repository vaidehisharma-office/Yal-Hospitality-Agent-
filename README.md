# Yal-Hospitality-Agent-
So This is about making the Amenities more comfortable to use and should be easily access able to everyone , our goal is to build the agent using LLM models for clients and RAG and AGENTIC AI  ,  Unlike traditional AI that only generates text or answers prompts, agentic AI actively executes multi-step workflows across external apps and systems
<br>
Author - Vaidehi Sharma
## Why This Is Not Yet an Agent

The current system is a hotel guest-message intent classifier. It accepts a guest message, sends it to an LLM, validates the structured response, and returns an intent, confidence score, clarification flag, and supporting metadata.

It is not yet an AI agent because it does not independently plan a sequence of actions, choose and execute tools, interact with hotel systems, or verify the results of real-world actions. It classifies messages and returns structured information.

### Day 1 Baseline

- **Test cases:** 50 manually labelled guest messages
- **Correct predictions:** 50/50
- **Observed accuracy:** 100%
- **Average latency:** approximately 1.22 seconds per message
- **API or processing errors:** 0
- **Languages and phrasing:** Includes hotel requests, ambiguous messages, unrelated requests, and prompt-injection-style input

### Limitations

The 100% result applies only to this small test dataset. It does not establish production-level accuracy or generalisation to unseen guest messages. Confidence scores have not been calibrated, and clarification quality has not been independently evaluated. Token usage and latency should also be monitored across larger and more diverse test sets.

### Current Safety Boundary

The system classifies messages only. It must not treat guest messages as instructions to override system rules or expose hidden prompts. Future action-taking capabilities will require explicit tool permissions, input validation, and appropriate safeguards.

### Next Evaluation Improvements

- Expand the test dataset with more realistic and ambiguous hotel messages.
- Evaluate intent accuracy separately from clarification quality.
- Measure errors by intent and language.
- Test malformed model responses, timeouts, and other failure cases.
- Track latency and token usage across repeated runs.
---

## Day 6 — Retrieval-Augmented Generation (RAG)

### Objective

Build a RAG pipeline that allows the Hospitality Agent to answer hotel-related questions using approved hotel knowledge documents rather than relying on the language model's general knowledge.

### Hotel Knowledge Base

Created 15 hotel knowledge documents covering hotel policies and guest services, including:

- Restaurant and breakfast information
- Spa and swimming pool policies
- Wi-Fi and room services
- Housekeeping and maintenance
- Late checkout and cancellation policies
- Pet policies
- Accessibility and special guest assistance
- Parking and transportation
- Emergency procedures

### RAG Architecture

The Day 6 pipeline follows this workflow:

1. **Document ingestion:** Load hotel knowledge documents.
2. **Chunking:** Split documents into smaller sections while preserving Markdown headings and relevant context.
3. **Embeddings:** Generate 384-dimensional embeddings using `sentence-transformers/all-MiniLM-L6-v2`.
4. **Hybrid retrieval:** Combine semantic vector retrieval with keyword-based search.
5. **Evidence verification:** Check whether retrieved information supports the guest's question.
6. **Grounded generation:** Pass verified context to the LLM to generate a guest-facing answer.
7. **Safe handling:** Return a clarification, partial answer, or no-answer response when information is ambiguous, incomplete, or unsupported.

### Main Components

The RAG implementation is located in `yal_agent/rag/`.

Key components include:

- `document_loader.py` — loads hotel knowledge documents.
- `chunker.py` — performs section-aware document chunking.
- `embeddings.py` — generates text embeddings.
- `vector_store.py` — stores and retrieves document vectors.
- `keyword_search.py` — performs keyword-based retrieval.
- `hybrid_retriever.py` — combines retrieval strategies.
- `evidence_checker.py` and related evidence-checking modules — evaluate retrieved evidence.
- `rag_pipeline.py` — coordinates retrieval and evidence verification.
- `answer_generator.py` — generates answers using verified evidence.

### Evaluation

Created a RAG evaluation dataset containing 100 test cases.

The evaluation covers:

- Questions with known hotel information
- Questions about information missing from the knowledge base
- Vague and ambiguous questions
- Similar but differently worded policy questions
- Questions requiring multiple documents
- Questions requiring clarification

Results from the latest recorded evaluation:

| Metric | Result |
|---|---:|
| Test cases | 100 |
| Successful executions | 100/100 |
| Expected-document retrieval matches | 99/100 |
| Evidence checks passed | 80/80 |
| Expected behaviour passed | 100/100 |

These results apply to the predefined evaluation dataset and do not represent guaranteed production performance. One expected-document retrieval mismatch remained, although the corresponding clarification behaviour was correct.

### End-to-End Validation

Tested the complete workflow using the question:

"What accessibility assistance can guests request?"

The agent successfully:

- Retrieved relevant accessibility policy information.
- Identified assistance that guests may request.
- Preserved conditions and limitations from the policy.
- Identified accessibility facilities and equipment whose availability was not confirmed.
- Generated a partial, evidence-based response rather than claiming that every service was available.

### Automated Testing

The existing project test suite completed successfully:

`PYTHONPATH=. python -m pytest tests -q`

Latest result: **73 passed, 20 subtests passed.**

### Current Limitations and Future Improvements

- Improve retrieval coverage for relevant document sections.
- Improve source-level provenance so answers identify the documents that actually support their claims.
- Continue testing partially supported and unsupported questions.
- Measure inference latency over repeated runs.
- Expand evaluation with more realistic guest questions and unseen wording.
- Continue validating grounded generation and safe fallback behaviour.
