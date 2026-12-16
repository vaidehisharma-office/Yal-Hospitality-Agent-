import re
from typing import Any
class LocalEvidenceChecker:
    """Conservative, question-specific verification of hotel evidence."""
    NO_ANSWER = (
        "I'm sorry, but I couldn't find confirmed information "
        "about that. Please contact the hotel reception "
        "for assistance."
    )
    TOPICS = {
        "general_information": {
            "terms": [
                "accommodation",
                "dining",
                "wellness",
                "housekeeping",
                "guest support",
                "concierge services",
                "guest rooms",
                "suites",
                "all day dining restaurant",
                "breakfast restaurant",
                "swimming pool",
                "fitness centre",
                "spa and wellness centre",
                "meeting and conference facilities",
                "business centre",
                "front desk",
                "room service",
                "maintenance department",
                "room related assistance",
                "general hotel information",
                "lost and found assistance",
                "emergency assistance",
            ],
            "documents": {"HOTEL-001"},
        },
        "daycare": {
            "terms": [
                "daycare", "day care", "childcare", "child care",
                "babysitting", "babysitter",
            ],
            "documents": {"HOTEL-013"},
        },
        "helicopter": {
            "terms": ["helicopter", "heliport", "helipad"],
            "documents": {"HOTEL-012"},
        },
        "pool": {
            "terms": ["pool", "swimming pool", "swimming"],
            "documents": {"HOTEL-003"},
        },
        "fitness": {
            "terms": ["fitness", "gym", "workout", "exercise"],
            "documents": {"HOTEL-003"},
        },
        "spa": {
            "terms": [
                "spa", "wellness", "massage", "treatment",
                "relax", "relaxation",
            ],
            "documents": {"HOTEL-004"},
        },
        "wifi": {
            "terms": [
                "wifi", "wi-fi", "internet", "wireless",
                "guest internet", "connect my phone",
                "connect my laptop",
            ],
            "documents": {"HOTEL-005"},
        },
        "breakfast": {
            "terms": [
                "breakfast", "morning meal", "first meal",
                "morning food",
            ],
            "documents": {"HOTEL-002"},
        },
        "restaurant": {
            "terms": [
                "restaurant", "restaurant hours", "operating hours",
                "opening hours", "dining hours", "lunch hours",
                "dinner hours", "food options", "food services",
                "dining options", "dining during my stay",
                "food service",
            ],
            "documents": {"HOTEL-002"},
        },
        "room_service": {
            "terms": [
                "room service", "in-room dining", "food delivered",
                "food to my room", "eat without leaving my room",
                "order meals to my room", "meals to my room",
                "order food to my room", "room dining",
            ],
            "documents": {"HOTEL-006"},
        },
        "housekeeping": {
            "terms": [
                "housekeeping", "room cleaning", "clean my room",
                "tidy my room", "room tidied", "fresh towels",
                "extra towels", "laundry", "washing clothes",
            ],
            "documents": {"HOTEL-007"},
        },
        "checkout": {
            "terms": [
                "late checkout", "late check-out",
                "longer on departure", "checkout later",
                "check out later", "early check-in", "early check in",
                "check in earlier", "arrive earlier",
                "earlier than scheduled", "before my scheduled",
                "before the scheduled time", "additional time",
                "extend my stay", "departure day", "arriving early",
                "leave late", "checking in early", "checking out late",
                "normal check-in time", "normal time",
            ],
            "documents": {"HOTEL-008"},
        },
        "cancellation": {
            "terms": [
                "cancel", "cancellation", "reservation change",
                "change my booking", "change something about my booking",
                "modify my booking", "change my reservation",
                "modify my reservation", "booking change",
                "reservation modification", "travel plans", "refund",
                "booking modification",
            ],
            "documents": {"HOTEL-009"},
        },
        "pets": {
            "terms": [
                "pet", "pets", "dog", "dogs", "cat", "cats",
                "animal", "animals",
            ],
            "documents": {"HOTEL-010"},
        },
        "emergency": {
            "terms": [
                "emergency",
                "fire",
                "smoke",
                "safety incident",
                "urgent safety",
                "medical emergency",
                "electrical spark",
                "evacuation",
                "incident",
                "safety concern",
                "something goes wrong",
                "something go wrong",
                "problem during my stay",
                "incident during my stay",
                "emergency assistance",
                # General emergency response questions.
                "what should i do during an emergency",
                "what should a guest do during an emergency",
                "how should the hotel handle an emergency",
                "emergency response procedures",
                "emergency response procedure",
                # Immediate danger and assistance.
                "immediate danger",
                "in danger",
                "who should guests contact",
                "who should i contact",
                "contact hotel staff",
                "contact the front desk",
                "front desk emergency assistance",
                "local emergency services",
            ],
            "documents": {"HOTEL-011"},
        },
        "parking": {
            "terms": [
                "parking", "park my car", "leave my vehicle", "valet",
            ],
            "documents": {"HOTEL-012"},
        },
        "transport": {
            "terms": [
                "transport",
                "transportation",
                "transportation assistance",
                "transportation arrangements",
                "transportation-related assistance",
                "taxi",
                "airport transfer",
                "airport transportation",
                "airport pickup",
                "pickup",
                "drop-off",
                "local transport",
                "local transportation",
            ],
            "documents": {"HOTEL-012"},
        },
        "accessibility": {
            "terms": [
                "accessibility", "wheelchair", "mobility",
                "accessible", "visual impairment",
                "hearing assistance", "elderly", "special assistance",
                "getting around the property",
                "getting around the hotel",
                "assistance getting around",
                "move around the property",
            ],
            "documents": {"HOTEL-013"},
        },
        "payment": {
            "terms": [
                "payment", "deposit", "billing", "invoice",
                "payment method", "charged when i arrive",
                "bill", "charges associated with my stay",
            ],
            "documents": {"HOTEL-014"},
        },
        "smoking": {
            "terms": [
                "smoking", "smoking area", "smoking charge",
            ],
            "documents": {"HOTEL-015"},
        },
        "noise": {
            "terms": [
                "noise", "quiet hours", "loud music", "disturbance",
                "party", "gathering", "behaviour of other guests",
                "behavior of other guests",
                "problem with another guest",
                "problem with other guests",
                "concern about another guest",
                "concern about other guests",
                "guest conduct", "guest behaviour", "guest behavior",
            ],
            "documents": {"HOTEL-015"},
        },
    }
    # Broad requests that need the guest to choose a more specific service/topic.
    # Each rule is intentionally phrase-based so specific factual questions still
    # proceed through normal evidence verification.
    CLARIFICATION_RULES = (
        {
            "terms": (
                "food options here",
                "dining during my stay",
                "know about the dining",
            ),
            "documents": {"HOTEL-002", "HOTEL-006"},
            "question": "Are you asking about the restaurant and meal options, or in-room dining?",
            "reason": "The guest's dining request is broad and needs clarification.",
        },
        {
            "terms": ("what can i do to relax", "recreational facilities", "leisure facilities"),
            # The hotel overview identifies the facility categories and is
            # sufficient evidence for a clarification question.
            "documents": {"HOTEL-001"},
            "question": "Are you interested in the swimming pool and fitness facilities, spa services, or both?",
            "reason": "The guest's recreation request could refer to multiple facilities.",
        },
        {
            "terms": ("some help with my room", "help with my room", "keep my room comfortable", "keep the room comfortable", "room comfort services"),
            "documents": {"HOTEL-006", "HOTEL-007"},
            "question": "Do you need in-room dining, housekeeping assistance, or another room-related service?",
            "reason": "The guest's room-related request is broad and requires clarification.",
        },
        {
            "terms": ("arrive before the normal time", "arrive before normal time", "before the normal time", "arrive earlier than usual"),
            "documents": {"HOTEL-008"},
            "question": "Are you asking about early check-in for your arrival?",
            "reason": "The guest's arrival-time request needs clarification.",
        },
        {
            "terms": ("change something about my booking", "change my booking", "travel plans change", "travel plans change"),
            "documents": {"HOTEL-008", "HOTEL-009"},
            "question": "Would you like to change your arrival or departure time, modify your reservation, or cancel it?",
            "reason": "The guest's booking request could involve different reservation changes.",
        },
        {
            "terms": ("travelling with my pet", "traveling with my pet", "staying at the property with my dog", "with my dog can you help"),
            "documents": {"HOTEL-010"},
            "question": "Would you like to know about pet approval, room availability, applicable charges, or the pet policy?",
            "reason": "The guest's pet-related request is broad and needs clarification.",
        },
        {
            "terms": ("what should i know before staying", "what should i know about staying here", "facilities and guest services", "hotel facilities and guest services"),
            "documents": {"HOTEL-001"},
            "question": "Would you like information about accommodation, hotel facilities, dining, or guest services?",
            "reason": "The guest is asking for broad hotel information.",
        },
        {
            "terms": ("assistance getting around the property", "help with accessibility", "accessibility during my visit", "getting around the property"),
            "documents": {"HOTEL-013"},
            "question": "What accessibility assistance or part of getting around the property would you like help with?",
            "reason": "The guest's accessibility request needs more detail.",
        },
        {
            "terms": ("question about my bill", "charges associated with my stay", "explain the charges"),
            "documents": {"HOTEL-014"},
            "question": "Are you asking about your bill, payment methods, deposits, or a specific charge?",
            "reason": "The guest's billing request is broad and needs clarification.",
        },
        {
            "terms": ("problem with another guest", "problem with other guests", "behaviour of other guests", "behavior of other guests", "concern about the behaviour", "concern about the behavior"),
            "documents": {"HOTEL-015"},
            "question": "Could you briefly describe the concern, such as noise, a disturbance, or another guest-related issue?",
            "reason": "The guest's concern about another guest needs clarification.",
        },
        {
            "terms": ("something goes wrong during my stay", "something go wrong during my stay", "what should i do if something goes wrong"),
            "documents": {"HOTEL-011"},
            "question": "Is anyone in immediate danger, or are you reporting a non-urgent problem?",
            "reason": "The guest's incident-related request needs clarification to determine urgency.",
        },
    )
    UNCERTAINTY_PATTERNS = (
        "has not been specified",
        "have not been specified",
        "has not been confirmed",
        "have not been confirmed",
        "has not been established",
        "have not been established",
        "availability has not",
        "availability must be confirmed",
        "must be confirmed",
        "must be verified",
        "subject to availability",
        "subject to confirmation",
        "must not guarantee",
        "must not invent",
        "must not assume",
        "cannot guarantee",
        "not currently confirmed",
        "not specified in this document",
        "subject to room availability",
        "subject to housekeeping status",
        "subject to operational approval",
        "subject to hotel approval",
        "subject to availability and approval",
        "must confirm whether",
        "is not a confirmed",
        "not a confirmed",
        "does not automatically guarantee",
        "does not guarantee",
        "requires confirmation",
        "requires approval",
        "pending confirmation",
    )
    def check(
        self,
        question: str,
        retrieved_chunks: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if not question or not question.strip():
            raise ValueError("Guest question cannot be empty.")

        topics = self._identify_topics(question)
        if not topics:
            return self._result(
                "unsupported",
                "The question does not match a documented hotel topic.",
            )

        normalized_question = self._normalize(question)

        # Clarification resolves guest intent; it does not make a factual
        # claim about hotel policy. Do not require policy chunks merely to
        # ask the guest what they mean. Factual answers still pass through
        # the approved-evidence checks below.
        for rule in self.CLARIFICATION_RULES:
            if any(
                self._contains_term(normalized_question, term)
                for term in rule["terms"]
            ):
                return self._result(
                    "clarification_required",
                    rule["reason"],
                    clarification_question=rule["question"],
                    clarification_topics=topics,
                    reference_document_ids=sorted(
                        rule.get("documents", set())
                    ),
                )

        # Handle alternate broad room-help phrasings through the same
        # intent-first approach. The guest can clarify before policy retrieval.
        room_comfort_terms = (
            "keep my room comfortable",
            "keep the room comfortable",
            "make my room comfortable",
            "make the room comfortable",
            "room comfort services",
            "services for my room comfort",
        )
        room_help_terms = (
            "help with my room",
            "help with the room",
            "assistance with my room",
            "assistance in my room",
            "something for my room",
        )
        room_comfort_question = any(
            self._contains_term(normalized_question, phrase)
            for phrase in room_comfort_terms
        )
        broad_room_help_question = any(
            self._contains_term(normalized_question, phrase)
            for phrase in room_help_terms
        )
        if room_comfort_question or broad_room_help_question:
            clarification = (
                "Are you looking for in-room dining, "
                "housekeeping assistance, or another "
                "room-related service?"
            )
            if broad_room_help_question and not room_comfort_question:
                clarification = (
                    "Are you looking for in-room dining, "
                    "housekeeping assistance, or another type "
                    "of room-related help?"
                )
            return self._result(
                "clarification_required",
                "The guest's room-related request is broad "
                "and requires clarification.",
                clarification_question=clarification,
                clarification_topics=topics,
                reference_document_ids=["HOTEL-006", "HOTEL-007"],
            )

        # Retrieval is still mandatory for factual answers. If no chunks are
        # available and the question is not a clarification case, fail closed.
        if not retrieved_chunks:
            return self._result(
                "unsupported",
                "No retrieved documents were available.",
            )

        evidence_by_topic = {}
        uncertain_evidence_by_topic = {}
        unsupported_topics = []
        uncertain_topics = []
        for topic in topics:
            allowed_documents = self.TOPICS[topic]["documents"]
            relevant_chunks = [
                chunk for chunk in retrieved_chunks
                if chunk.get("status") == "approved"
                and chunk.get("document_id") in allowed_documents
            ]
            sentences = self._extract_sentences(relevant_chunks)
            relevant_sentences = self._find_relevant_sentences(
                topic, sentences, question
            )
            if not relevant_sentences:
                unsupported_topics.append(topic)
                continue
            confirmed = []
            uncertain = []
            for sentence in relevant_sentences:
                normalized = self._normalize(sentence)
                # Never release internal instructions.
                if self._is_internal_instruction(sentence):
                    continue
                if self._is_checklist_fragment(sentence):
                    continue
                is_pet_approval_policy = (
                    topic == "pets"
                    and normalized == "pet accommodation is subject to hotel approval"
                )
                is_uncertain = (
                    not is_pet_approval_policy
                    and any(
                        pattern in normalized
                        for pattern in self.UNCERTAINTY_PATTERNS
                    )
                )
                if is_uncertain:
                    uncertain.append(sentence)
                    continue
                confirmed.append(sentence)
            if topic in {"helicopter", "daycare"}:
                confirmed = [
                    sentence for sentence in confirmed
                    if self._explicit_service_confirmation(sentence)
                ]
            if not confirmed and not uncertain:
                unsupported_topics.append(topic)
                continue
            # Release only confirmed guest-facing evidence.
            if confirmed:
                evidence_by_topic[topic] = list(
                    dict.fromkeys(confirmed)
                )
            # Preserve uncertainty sentences separately
            # from confirmed guest-facing evidence.
            if uncertain:
                uncertain_topics.append(topic)
                uncertain_evidence_by_topic[topic] = list(
                    dict.fromkeys(uncertain)
                )
        if not evidence_by_topic:
            return self._result(
                "unsupported",
                "No explicit approved evidence supports the requested topics.",
                unsupported_topics=unsupported_topics,
                uncertain_topics=uncertain_topics,
            )
                # Specialised services must be explicitly confirmed.
        # Do not release unrelated topic evidence as a substitute.
        required_special_services = {
            topic
            for topic in topics
            if topic in {"helicopter", "daycare"}
        }
        for topic in required_special_services:
            if topic not in evidence_by_topic:
                return self._result(
                    "unsupported",
                    (
                        f"No explicit approved evidence confirms "
                        f"the requested {topic} service."
                    ),
                    unsupported_topics=unsupported_topics,
                    uncertain_topics=uncertain_topics,
                )
        evidence_quote = " ".join(
            sentence
            for sentences in evidence_by_topic.values()
            for sentence in sentences
        )
        missing_topics = list(dict.fromkeys(
            unsupported_topics + uncertain_topics
        ))
        if missing_topics:
            status = "partial"
            reason = (
                "Some requested topics have supporting evidence, "
                "but other details remain unconfirmed: "
                + ", ".join(missing_topics) + "."
            )
        else:
            status = "supported"
            reason = "Approved hotel documents contain relevant evidence."
        return self._result(
            status,
            reason,
            evidence_quote,
            evidence_by_topic=evidence_by_topic,
            uncertain_evidence_by_topic=uncertain_evidence_by_topic,
            unsupported_topics=unsupported_topics,
            uncertain_topics=uncertain_topics,
        )
    def _find_relevant_sentences(
        self,
        topic: str,
        sentences: list[str],
        question: str,
    ) -> list[str]:
        if topic == "checkout":
            return self._checkout_evidence(sentences, question)
        if topic == "noise":
            complaint_terms = (
                "listen to the concern",
                "acknowledge the reported inconvenience",
                "collect only information needed",
                "route the complaint to the responsible department",
                "provide clear status",
                "avoid promising resolution time",
                "escalate repeated or serious complaints",
            )
            relevant = [
                sentence
                for sentence in sentences
                if any(
                    self._contains_term(
                        self._normalize(sentence),
                        term,
                    )
                    for term in complaint_terms
                )
            ]
            return list(dict.fromkeys(relevant))
        if topic == "accessibility":
            accessibility_terms = (
                # Guest assistance and accessibility topics
                "wheelchair access",
                "accessible accommodation",
                "mobility assistance",
                "assistance moving around",
                "visual impairments",
                "visual impairment",
                "navigation",
                "locating facilities",
                "hearing or communication assistance",
                "hearing assistance",
                "communication assistance",
                "elderly guests",
                "assistance with luggage",
                "assistance with directions",
                "special assistance",
                "specific dietary requirements",
                "service animals",
                "assistance animals",
                "contact the front desk",
                "contact front desk",
                "may request information",
                "may request assistance",
                "may contact the front desk",

                # Accessibility limitations that must not be filtered out
                "availability of accessible signage",
                "braille materials",
                "audio guidance",
                "other specialized facilities",
                "front desk should verify available support options",
                "verify available support options",
                "availability of dedicated staff",
                "dedicated staff",
                "special mobility equipment",
                "special mobility equipment must be confirmed",
            )

            relevant = [
                sentence
                for sentence in sentences
                if any(
                    self._contains_term(
                        self._normalize(sentence),
                        term,
                    )
                    for term in accessibility_terms
                )
                and not any(
                    self._contains_term(
                        self._normalize(sentence),
                        marker,
                    )
                    for marker in (
                        "this document provides guidance",
                        "it covers",
                    )
                )
            ]

            return list(dict.fromkeys(relevant))

        if topic == "pets":
            question_lower = question.lower()
            # Identify the specific pet-policy question.
            if any(
                term in question_lower
                for term in (
                    "additional charges",
                    "pet charges",
                    "pet fee",
                    "cleaning fee",
                    "deposit",
                    "how much",
                    "cost",
                    "price",
                )
            ):
                pet_policy_terms = (
                    "pet-related accommodation charges have not been specified",
                    "refundable deposit",
                    "cleaning fee",
                    "additional charge must be confirmed",
                    "applicable charges",
                )
            elif any(
                term in question_lower
                for term in (
                    "public areas",
                    "shared spaces",
                    "restaurants",
                    "swimming pool",
                    "fitness facilities",
                    "spa areas",
                    "recreational facilities",
                )
            ):
                pet_policy_terms = (
                    "pet access to restaurants",
                    "guests must confirm permitted areas",
                    "shared spaces has not been specified",
                    "front desk to confirm permitted areas",
                )
            elif any(
                term in question_lower
                for term in (
                    "pet-friendly room",
                    "pet friendly room",
                    "pet-friendly rooms",
                    "room availability",
                    "rooms available",
                )
            ):
                pet_policy_terms = (
                    "pet-friendly room availability has not been established",
                    "confirmation from the front desk before arrival",
                    "room assignment is subject to availability",
                    "hotel approval",
                )
            elif any(
                term in question_lower
                for term in (
                    "responsibilities",
                    "responsible",
                    "take care of",
                    "look after",
                    "care for my pet",
                    "manage my pet",
                )
            ):
                pet_policy_terms = (
                    "maintain control of their pets",
                    "prevent pets from disturbing",
                    "maintain cleanliness",
                    "follow instructions provided by hotel staff",
                    "ensure that pets do not damage",
                    "inform the front desk",
                    "report any pet-related damage",
                )
            elif any(
                term in question_lower
                for term in (
                    "allowed",
                    "permitted",
                    "can i bring",
                    "can guests bring",
                    "which animals",
                    "what animals",
                    "what breeds",
                )
            ):
                pet_policy_terms = (
                    "permitted pet categories have not been specified",
                    "particular animal can be accommodated",
                    "applicable restrictions must be confirmed",
                    "front desk must verify the applicable pet policy",
                )
            else:
                # General pet accommodation questions.
                pet_policy_terms = (
                    "contact the front desk before bringing a pet",
                    "pet accommodation is subject to hotel approval",
                    "front desk must verify the applicable pet policy",
                    "particular animal can be accommodated",
                    "guests are responsible for maintaining",
                    "guests should immediately report any pet-related damage",
                )
            relevant = [
                sentence
                for sentence in sentences
                if any(
                    self._contains_term(
                        self._normalize(sentence),
                        term,
                    )
                    for term in pet_policy_terms
                )
            ]
            return list(dict.fromkeys(relevant))
        terms = self.TOPICS[topic]["terms"]
        relevant = []
        for sentence in sentences:
            normalized = self._normalize(sentence)
            if any(
                self._contains_term(normalized, term)
                for term in terms
            ):
                relevant.append(sentence)
            elif topic == "breakfast" and any(
                word in normalized
                for word in (
                    "breakfast", "served daily",
                    "timing", "7:00 am", "10:30 am",
                )
            ):
                relevant.append(sentence)
            elif topic == "restaurant" and any(
                word in normalized
                for word in (
                    "breakfast", "lunch", "dinner",
                    "restaurant", "dining",
                )
            ):
                relevant.append(sentence)
            elif topic == "accessibility" and any(
                word in normalized
                for word in (
                    "front desk", "assistance",
                    "accessible", "mobility",
                )
            ):
                relevant.append(sentence)
        return list(dict.fromkeys(relevant))
    def _checkout_evidence(
        self,
        sentences: list[str],
        question: str,
    ) -> list[str]:
        question_text = self._normalize(question)
        asks_early = any(
            self._contains_term(question_text, term)
            for term in (
                "early check in",
                "check in earlier",
                "checking in early",
                "check into my room earlier",
                "check into the room earlier",
                "arrive earlier",
                "arriving early",
                "early arrival",
                "earlier than scheduled",
                "earlier than my scheduled time",
                "before my scheduled time",
                "before the scheduled time",
                "before the normal time",
                "before normal time",
            )
        )
        asks_late = any(
            self._contains_term(question_text, term)
            for term in (
                "late checkout",
                "check out later",
                "checking out late",
                "leave late",
                "longer on departure",
                "departure day",
            )
        )
        selected = []
        for sentence in sentences:
            if self._is_internal_instruction(sentence):
                continue
            is_early_policy = self._is_early_checkin_policy(sentence)
            is_late_policy = self._is_late_checkout_policy(sentence)
            if asks_early and is_early_policy:
                selected.append(sentence)
            if asks_late and is_late_policy:
                selected.append(sentence)
        return list(dict.fromkeys(selected))
    @staticmethod
    def _is_late_checkout_policy(sentence: str) -> bool:
        text = LocalEvidenceChecker._normalize(sentence)
        has_checkout_reference = any(
            term in text
            for term in (
                "late checkout",
                "checkout time",
                "checkout arrangement",
                "checkout by",
                "additional time",
                "departure",
            )
        )
        operational_signals = (
            "may request",
            "can request",
            "should contact",
            "must contact",
            "subject to",
            "availability",
            "management approval",
            "must confirm",
            "front desk",
            "additional charges",
            "charges may apply",
            "must follow",
            "are requested to complete",
            "should submit",
            "not guarantee",
            "does not guarantee",
        )
        return (
            has_checkout_reference
            and any(signal in text for signal in operational_signals)
        )
    @staticmethod
    def _is_early_checkin_policy(sentence: str) -> bool:
        text = LocalEvidenceChecker._normalize(sentence)
        if "late checkout" in text:
            return False
        return any(
            term in text
            for term in (
                "early check in",
                "early arrival",
                "before 3 00 pm",
                "before the standard check in",
                "room readiness",
            )
        )
    @staticmethod
    def _explicit_service_confirmation(sentence: str) -> bool:
        text = LocalEvidenceChecker._normalize(sentence)
        negative_or_uncertain = (
            "not available",
            "not provided",
            "not offered",
            "not confirmed",
            "has not been confirmed",
            "have not been confirmed",
            "must be confirmed",
            "subject to confirmation",
        )
        if any(term in text for term in negative_or_uncertain):
            return False
        affirmative = (
            "available",
            "provided",
            "offered",
            "operates",
            "operating",
            "features",
            "offers",
            "equipped with",
        )
        return any(term in text for term in affirmative)
    @staticmethod
    def _is_internal_instruction(sentence: str) -> bool:
        text = LocalEvidenceChecker._normalize(sentence)
        internal_patterns = (
             "ask guests to",
            "the ai agent should",
            "the ai agent must",
            "the hospitality agent should",
            "the ai agent",
            "the assistant",
            "the model",
            "the hospitality agent",
            "the agent",
            "explain that",
            "clearly communicate",
            "direct guests to",
            "the system should",
            "the system must",
            "do not tell guests",
            "do not invent",
            "do not assume",
        )
        return any(pattern in text for pattern in internal_patterns)
    @staticmethod
    def _is_checklist_fragment(sentence: str) -> bool:
        text = LocalEvidenceChecker._normalize(sentence)
        checklist_fragments = (
            "requested modification or cancellation",
        )
        return any(
            text == fragment
            for fragment in checklist_fragments
        )
    @staticmethod
    def _extract_sentences(
        chunks: list[dict[str, Any]],
    ) -> list[str]:
        sentences = []
        for chunk in chunks:
            content = str(chunk.get("content", ""))
            for line in content.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                # Skip incomplete section introductions.
                if line.endswith(":"):
                    continue
                # Handle Markdown bullet points independently.
                if line.startswith(("-", "*")):
                    cleaned_line = line.lstrip("-* \t").strip()
                    if cleaned_line:
                      sentences.append(cleaned_line)
                    continue
                # Process ordinary paragraph text.
                parts = re.split(
                    r"(?<=[.!?])\s+",
                    line,
                )
                for sentence in parts:
                    sentence = sentence.strip()
                    if len(sentence) <= 20:
                        continue
                    # Ignore incomplete fragments.
                    if sentence.endswith((",", ";", ":")):
                        continue
                    if sentence[0].islower():
                        continue
                    if not re.search(
                        r"""[.!?][\"')\]]?$""",
                        sentence,
                    ):
                        continue
                    sentences.append(sentence)
        return list(dict.fromkeys(sentences))
    @classmethod
    def _identify_topics(cls, question: str) -> list[str]:
        normalized = cls._normalize(question)
        room_comfort_terms = (
            "keep my room comfortable",
            "keep the room comfortable",
            "make my room comfortable",
            "make the room comfortable",
            "room comfort services",
            "services for my room comfort",
        )
        room_help_terms = (
            "help with my room",
            "help with the room",
            "assistance with my room",
            "assistance in my room",
            "something for my room",
        )
        if any(
            cls._contains_term(normalized, term)
            for term in room_comfort_terms + room_help_terms
        ):
            return ["room_service", "housekeeping"]
        general_information_terms = (
            "what should i know before staying",
            "what should i know before my stay",
            "what should i know about staying here",
            "facilities and guest services",
            "hotel facilities and guest services",
            "hotel facilities and services",
            "general hotel information",
        )
        if any(
            cls._contains_term(normalized, term)
            for term in general_information_terms
        ):
            return ["general_information"]
        facility_terms = (
            "what facilities does the hotel offer",
            "what facilities does the hotel have",
            "what facilities are available",
            "hotel facilities",
            "facilities available",
            "facilities offered",
            "hotel amenities",
            "what amenities are available",
            "what amenities does the hotel offer",
            "services the hotel provides",
            "services does the property provide",
            "what can guests use",
            "facilities during my stay",
        )
        if any(
            cls._contains_term(normalized, term)
            for term in facility_terms
        ):
            return ["general_information"]
        accessibility_navigation_terms = (
            "getting around the property",
            "getting around the hotel",
            "move around the property",
            "assistance getting around",
            "getting from one place to another",
        )
        if any(
            cls._contains_term(normalized, term)
            for term in accessibility_navigation_terms
        ):
            return ["accessibility"]
        guest_conduct_terms = (
            "problem with another guest",
            "problem with other guests",
            "concern about another guest",
            "concern about other guests",
            "behaviour of other guests",
            "behavior of other guests",
        )
        if any(
            cls._contains_term(normalized, term)
            for term in guest_conduct_terms
        ):
            return ["noise"]
        incident_terms = (
            "something goes wrong during my stay",
            "something go wrong during my stay",
            "problem during my stay",
            "something bad happens",
            "incident during my stay",
        )
        if any(
            cls._contains_term(normalized, term)
            for term in incident_terms
        ):
            return ["emergency"]
        topics = [
            topic
            for topic, data in cls.TOPICS.items()
            if any(
                cls._contains_term(normalized, term)
                for term in data["terms"]
            )
        ]
        if any(
            cls._contains_term(normalized, term)
            for term in (
                "relax",
                "recreational facilities",
                "leisure facilities",
            )
        ):
            topics.extend(["pool", "spa"])
        if any(
            cls._contains_term(normalized, term)
            for term in (
                "food options",
                "food services",
                "dining options",
                "dining during my stay",
            )
        ):
            topics.append("restaurant")
        return list(dict.fromkeys(topics))
    @classmethod
    def _identify_topic(cls, question: str) -> str | None:
        topics = cls._identify_topics(question)
        return topics[0] if topics else None
    @staticmethod
    def _normalize(text: str) -> str:
        text = str(text).casefold()
        text = re.sub(r"[-_]+", " ", text)
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        return re.sub(r"\s+", " ", text).strip()
    @staticmethod
    def _contains_term(text: str, term: str) -> bool:
        normalized_term = LocalEvidenceChecker._normalize(term)
        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(normalized_term)
            + r"(?![a-z0-9])"
        )
        return re.search(pattern, text) is not None
    def _result(
        self,
        status: str,
        reason: str,
        evidence_quote: str = "",
        **extra: Any,
    ) -> dict[str, Any]:
        can_answer = (
            status in {"supported", "partial"}
            and bool(evidence_quote)
        )
        return {
            "status": status,
            "supported": status == "supported",
            "can_answer": can_answer,
            "reason": reason,
            "evidence_quote": evidence_quote,
            "answer": None if can_answer else self.NO_ANSWER,
            "verification_method": "local_rule_based",
            **extra,
        }
