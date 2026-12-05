# ==============================================================================
# Phase 6B: Dynamic AI Skills, Agentic Tools & Whisper STT Verification Suite
# ==============================================================================
import io
import unittest.mock
import uuid  # [CHAT FIX 2]
from contextlib import asynccontextmanager  # [CHAT FIX 2]

import pytest
from httpx import AsyncClient, Response  # [CHAT FIX 2]

from app.engines.guard import STUDY_DISCLAIMER, policy_guard
from app.engines.llm import MultiTierLlmEngine
from app.engines.rag import rag_engine
from app.engines.skills import skill_engine
from app.engines.storage import DEFAULT_UNIVERSITY_ID, storage_engine  # [CHAT FIX 2]
from app.engines.tools import tool_engine
from app.engines.web_search import web_search_engine  # [CHAT FIX 2]
from tests.conftest import TenantTestState  # [TENANT FIX]


@pytest.fixture(autouse=True)
def mock_r2_artifact_upload(monkeypatch):
    """Keep the reservation and upload boundaries synthetic."""
    monkeypatch.setattr(
        "app.engines.skills.schedule_uncommitted_object_cleanup", unittest.mock.AsyncMock()
    )
    monkeypatch.setattr(
        "app.engines.skills.r2_storage.upload_bytes",
        unittest.mock.AsyncMock(return_value="https://mock-r2-url/test"),
    )
    monkeypatch.setattr(  # [CHAT FIX 2]
        type(storage_engine),  # [CHAT FIX 2]
        "is_configured",  # [CHAT FIX 2]
        property(lambda _: True),  # [CHAT FIX 2]
    )  # [CHAT FIX 2]


# ------------------------------------------------------------------------------
# 1. 3-Pool Hybrid Retrieval & Confidence Classification Tests
# ------------------------------------------------------------------------------
def test_confidence_classification_logic():
    """Verify that RRF and dense scores correctly categorize confidence."""
    assert rag_engine.classify_confidence(dense_score=0.75, rrf_score=0.035) == "HIGH"
    assert rag_engine.classify_confidence(dense_score=0.45, rrf_score=0.020) == "MEDIUM"
    assert rag_engine.classify_confidence(dense_score=0.20, rrf_score=0.010) == "LOW"


@pytest.mark.asyncio
async def test_unavailable_retrieval_storage_does_not_fall_through_to_web_search():
    """An infrastructure outage is not a successful empty search."""
    with pytest.raises(ConnectionError):
        await rag_engine.retrieve_context(
            query="What is the MOA of HCTZ in HTN?",
            university_id=DEFAULT_UNIVERSITY_ID,
            match_count=2,
        )


# ------------------------------------------------------------------------------
# 2. Dynamic Skills Execution Tests (.docx, .pdf, .pptx, charts, flashcards)
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_skill_create_doc_generates_valid_docx():
    """Verify Word document generation produces valid docx artifact payload nested under university."""
    payload = await skill_engine.execute_create_doc(
        title="Hypertension Pharmacotherapy Review",
        sections=[
            {
                "heading": "First-Line Agents",
                "body": "Thiazide diuretics, CCBs, and ACE inhibitors.",
                "bullet_points": ["Hydrochlorothiazide 25mg daily", "Amlodipine 5-10mg daily"],
            }
        ],
        university_id="01a07664-7a69-7ce0-ad6a-b219462cbde3",
        user_id="018f3a10-0001-7000-8000-000000000001",  # [CHAT FIX]
    )
    assert payload.skill_name == "create_doc"
    assert payload.file_extension == "docx"
    assert payload.storage_key.startswith(
        "01a07664-7a69-7ce0-ad6a-b219462cbde3/private/018f3a10-0001-7000-8000-000000000001/artifacts/"  # [CHAT FIX]
    )
    assert payload.storage_key.endswith(".docx")
    assert payload.download_url is not None


@pytest.mark.asyncio
async def test_skill_create_pdf_generates_valid_pdf():
    """Verify PyMuPDF generates a valid PDF cheat sheet artifact nested under university."""
    payload = await skill_engine.execute_create_pdf(
        title="Antimicrobial Susceptibility Pocket Guide",
        content="Beta-lactams inhibit peptidoglycan transpeptidase cell wall cross-linking.",
        university_id="01a07664-7a69-7ce0-ad6a-b219462cbde3",
        user_id="018f3a10-0001-7000-8000-000000000001",  # [CHAT FIX]
    )
    assert payload.skill_name == "create_pdf"
    assert payload.file_extension == "pdf"
    assert payload.storage_key.startswith(
        "01a07664-7a69-7ce0-ad6a-b219462cbde3/private/018f3a10-0001-7000-8000-000000000001/artifacts/"  # [CHAT FIX]
    )
    assert payload.storage_key.endswith(".pdf")
    assert payload.download_url is not None


@pytest.mark.asyncio
async def test_skill_create_pptx_generates_valid_presentation():
    """Verify python-pptx generates a PowerPoint slide deck artifact nested under university."""
    payload = await skill_engine.execute_create_pptx(
        title="Pharmacokinetics of Chemotherapeutics",
        subtitle="Departmental Seminar",
        slides=[
            {
                "title": "Phase I Metabolism",
                "bullet_points": ["CYP3A4 oxidation pathways", "Active metabolites formation"],
            }
        ],
        university_id="01a07664-7a69-7ce0-ad6a-b219462cbde3",
        user_id="018f3a10-0001-7000-8000-000000000001",  # [CHAT FIX]
    )
    assert payload.skill_name == "create_pptx"
    assert payload.file_extension == "pptx"
    assert payload.storage_key.startswith(
        "01a07664-7a69-7ce0-ad6a-b219462cbde3/private/018f3a10-0001-7000-8000-000000000001/artifacts/"  # [CHAT FIX]
    )
    assert payload.storage_key.endswith(".pptx")
    assert payload.download_url is not None


@pytest.mark.asyncio
async def test_skill_default_fallback_university_artifacts():
    """Reject implicit tenant defaults; retain explicit university artifact assertions. [CHAT FIX]"""
    with pytest.raises(ValueError, match="University and owner are required"):  # [CHAT FIX]
        await skill_engine.execute_create_md(  # [CHAT FIX]
            "Missing tenant",  # [CHAT FIX]
            "Offline",  # [CHAT FIX]
            user_id="018f3a10-0001-7000-8000-000000000001",  # [CHAT FIX]
        )  # [CHAT FIX]
    payload = await skill_engine.execute_create_md(
        title="Pharmacokinetics Overview",
        markdown_content="ADME processes overview.",
        university_id=DEFAULT_UNIVERSITY_ID,  # [CHAT FIX]
        user_id="018f3a10-0001-7000-8000-000000000001",  # [CHAT FIX]
    )
    assert payload.skill_name == "create_md"
    assert payload.file_extension == "md"
    assert payload.storage_key.startswith(  # [CHAT FIX]
        f"{DEFAULT_UNIVERSITY_ID}/private/018f3a10-0001-7000-8000-000000000001/artifacts/"  # [CHAT FIX]
    )  # [CHAT FIX]
    assert payload.storage_key.endswith(".md")
    assert payload.download_url is not None


@pytest.mark.asyncio
async def test_skill_flashcards_and_mnemonics():
    """Verify flashcard deck and mnemonic generation."""
    fc = await skill_engine.execute_generate_flashcards(
        topic="Beta Blockers",
        cards=[
            {
                "front": "Propranolol selectivity",
                "back": "Non-selective beta-1 and beta-2 receptor antagonist.",
                "difficulty": "medium",
            }
        ],
    )
    assert fc.skill_name == "generate_flashcards"
    assert fc.content["total"] == 1

    mn = await skill_engine.execute_generate_mnemonics(
        drug_or_class="Anticholinergic Toxicity",
        mnemonic="Blind as a bat, Mad as a hatter, Red as a beet, Hot as a hare, Dry as a bone",
        breakdown=["Mydriasis", "Delirium", "Flushing", "Hyperthermia", "Anhidrosis"],
    )
    assert mn.skill_name == "generate_mnemonics"
    assert len(mn.content["breakdown"]) == 5


@pytest.mark.asyncio
async def test_skill_chemical_structure():
    """Verify chemical structure SMILES rendering metadata."""
    chem = await skill_engine.execute_draw_chemical_structure(
        compound_name="Aspirin",
        smiles="CC(=O)OC1=CC=CC=C1C(=O)O",
        formula="C9H8O4",
    )
    assert chem.skill_name == "draw_chemical_structure"
    assert chem.content["smiles"] == "CC(=O)OC1=CC=CC=C1C(=O)O"
    assert "pubchem" in chem.content["depiction_url"]


# ------------------------------------------------------------------------------
# 3. Core AI Tools Execution Tests
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_tool_web_search_biomedical(monkeypatch: pytest.MonkeyPatch) -> None:  # [CHAT FIX 2]
    """Verify web search returns biomedical literature results."""
    monkeypatch.setattr(web_search_engine, "tavily_key", "offline-provider-fixture")  # [CHAT FIX 2]
    monkeypatch.setattr(web_search_engine, "_result_cache", {})  # [CHAT FIX 2]
    monkeypatch.setattr(  # [CHAT FIX 2]
        AsyncClient,  # [CHAT FIX 2]
        "post",  # [CHAT FIX 2]
        unittest.mock.AsyncMock(  # [CHAT FIX 2]
            return_value=Response(  # [CHAT FIX 2]
                200,  # [CHAT FIX 2]
                json={  # [CHAT FIX 2]
                    "results": [  # [CHAT FIX 2]
                        {  # [CHAT FIX 2]
                            "title": "Published research",  # [CHAT FIX 2]
                            "url": "https://pubmed.ncbi.nlm.nih.gov/12345678/",  # [CHAT FIX 2]
                            "content": "Real upstream result mocked for the unit test.",  # [CHAT FIX 2]
                        }  # [CHAT FIX 2]
                    ]  # [CHAT FIX 2]
                },  # [CHAT FIX 2]
            )  # [CHAT FIX 2]
        ),  # [CHAT FIX 2]
    )  # [CHAT FIX 2]
    result = await tool_engine.execute_web_search("Amoxicillin renal adjustment")
    assert "results" in result
    assert len(result["results"]) > 0


@pytest.mark.asyncio
async def test_tool_dispatcher_invalid_tool():
    """Verify tool dispatcher gracefully returns error for unrecognized tools."""
    result = await tool_engine.dispatch_tool("nonexistent_tool", {})
    assert "error" in result


# ------------------------------------------------------------------------------
# 4. Agentic SSE Stream with Tool Invocations
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_agentic_chat_streaming_tool_events(  # [TENANT FIX]
    client: AsyncClient,  # [TENANT FIX]
    tenant_state: TenantTestState,  # [TENANT FIX]
) -> None:  # [TENANT FIX]
    """Verify SSE streaming produces tool_start, artifact_ready, and tool_end events."""
    session_id = "018f3a30-0001-7000-8000-000000000002"
    payload = {
        "message": "Create a pptx presentation on Clinical Pharmacology and drug receptors.",
        "enable_rag": False,
        "enable_tools": True,
    }

    response = await client.post(
        f"/api/v1/ai/chat/sessions/{session_id}/stream",
        json=payload,
    )
    assert response.status_code == 200
    text = response.text
    assert "event: init" in text
    assert "event: thinking_chunk" in text
    assert "event: tool_start" in text
    assert "event: artifact_ready" in text
    assert "event: tool_end" in text
    assert "event: text_chunk" in text
    assert "event: done" in text


# ------------------------------------------------------------------------------
# 5. Voice Transcription STT Endpoint
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_voice_transcription_endpoint(  # [PRELAUNCH FIX]
    client: AsyncClient,  # [PRELAUNCH FIX]
    authenticated_student,  # [PRELAUNCH FIX]
):  # [PRELAUNCH FIX]
    """Verify POST /ai/chat/transcribe endpoint processes uploaded audio."""
    fake_audio = io.BytesIO(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00")
    files = {"file": ("mic_input.wav", fake_audio, "audio/wav")}

    response = await client.post(
        "/api/v1/ai/chat/transcribe",
        files=files,
    )
    assert response.status_code == 200
    data = response.json()
    assert "text" in data
    assert "provider" in data
    assert len(data["text"]) > 0


# ------------------------------------------------------------------------------
# 6. Post-LLM Policy Guard & Study Disclaimer
# ------------------------------------------------------------------------------
def test_output_safety_and_disclaimer():
    """Verify schema leaks are redacted and educational disclaimer is appended."""
    raw_output = "The table public.document_chunks contains vectors. Dosage is 500mg."
    is_safe, sanitized = policy_guard.check_output_safety(raw_output)
    assert "[internal_schema]" in sanitized
    assert "public.document_chunks" not in sanitized

    final_output = policy_guard.append_study_disclaimer(sanitized)
    assert "Educational Study Aid: PansGPT" in final_output
    assert STUDY_DISCLAIMER in final_output


# ------------------------------------------------------------------------------
# 7. Multi-Query Expansion & HyDE Passage Tests
# ------------------------------------------------------------------------------
def test_multi_query_expansion_generation():
    """Verify student queries are expanded into targeted pharmacological perspectives."""
    q_moa = "What is the mechanism of action of salbutamol in asthma?"
    expansions_moa = rag_engine.generate_multi_query_expansions(q_moa)
    assert len(expansions_moa) >= 2
    assert expansions_moa[0] == q_moa
    assert any("receptor" in e or "mechanism" in e for e in expansions_moa[1:])

    q_tox = "What are the adverse effects and toxicity of gentamicin?"
    expansions_tox = rag_engine.generate_multi_query_expansions(q_tox)
    assert len(expansions_tox) >= 2
    assert any("toxicities" in e or "adverse" in e for e in expansions_tox[1:])

    q_dose = "What is the clinical dosing and bioavailability of ciprofloxacin?"
    expansions_dose = rag_engine.generate_multi_query_expansions(q_dose)
    assert len(expansions_dose) >= 2
    assert any("pharmacokinetics" in e or "bioavailability" in e for e in expansions_dose[1:])


def test_hyde_hypothetical_monograph_generation():
    """Verify HyDE synthesizes authoritative pharmacological monograph passage."""
    query = "MOA of HCTZ in HTN"
    passage = rag_engine.generate_hyde_passage(query)
    assert "Pharmacology Monograph Section" in passage
    assert "Hydrochlorothiazide" in passage
    assert "Hypertension" in passage
    assert "Target receptors" in passage
    assert "ADME" in passage


# ------------------------------------------------------------------------------
# 8. Candidate Re-Ranking Multi-Factor Scoring Tests
# ------------------------------------------------------------------------------
def test_candidate_reranking_scoring_and_ordering():
    """Verify multi-factor composite scoring prioritizes high relevance and exact lexical matches."""
    query = "Mechanism of action of lisinopril in heart failure"
    candidates = [
        {
            "chunk_id": "chunk-1",
            "content": "General overview of introductory pharmacology and pharmacy law.",
            "dense_score": 0.50,
            "rrf_score": 0.015,
            "doc_title": "Pharmacy Orientation",
            "course_code": "PCG 101",
        },
        {
            "chunk_id": "chunk-2",
            "content": "Lisinopril is an ACE inhibitor preventing conversion of Angiotensin I to II.",
            "dense_score": 0.70,
            "rrf_score": 0.030,
            "doc_title": "Cardiovascular Pharmacology Slides",
            "course_code": "PCL 401",
        },
        {
            "chunk_id": "chunk-3",
            "content": "Aspirin acetylates COX-1 irreversibly inhibiting thromboxane A2.",
            "dense_score": 0.60,
            "rrf_score": 0.025,
            "doc_title": "Antiplatelet Drugs",
            "course_code": "PCL 402",
        },
    ]

    reranked = rag_engine.rerank_candidates(query, candidates, top_k=2)
    assert len(reranked) == 2
    # chunk-2 has ACE inhibitor, lisinopril, high dense score, and metadata match -> must be #1
    assert reranked[0]["chunk_id"] == "chunk-2"
    assert "rerank_score" in reranked[0]
    assert reranked[0]["rerank_score"] > reranked[1]["rerank_score"]


# ------------------------------------------------------------------------------
# 9. Absence Policy & Autonomous Web Search Fallback Tests
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_empty_lookup_can_return_external_evidence_without_a_canned_reply(  # [CHAT FIX 2]
    monkeypatch: pytest.MonkeyPatch,  # [CHAT FIX 2]
) -> None:  # [CHAT FIX 2]
    """The legacy explicit fallback preserves real evidence without an absence banner."""
    from app.core.config import settings
    from app.engines import rag as rag_module

    @asynccontextmanager
    async def empty_store():
        yield unittest.mock.MagicMock(fetch=unittest.mock.AsyncMock(return_value=[]))

    monkeypatch.setattr(rag_module, "get_db_connection", empty_store)
    monkeypatch.setattr(settings, "WEB_SEARCH_ENABLED", True)
    monkeypatch.setattr(web_search_engine, "tavily_key", "offline-provider-fixture")  # [CHAT FIX 2]
    monkeypatch.setattr(web_search_engine, "_result_cache", {})  # [CHAT FIX 2]
    monkeypatch.setattr(  # [CHAT FIX 2]
        AsyncClient,  # [CHAT FIX 2]
        "post",  # [CHAT FIX 2]
        unittest.mock.AsyncMock(  # [CHAT FIX 2]
            return_value=Response(  # [CHAT FIX 2]
                200,  # [CHAT FIX 2]
                json={  # [CHAT FIX 2]
                    "results": [  # [CHAT FIX 2]
                        {  # [CHAT FIX 2]
                            "title": "Published research",  # [CHAT FIX 2]
                            "url": "https://pubmed.ncbi.nlm.nih.gov/12345678/",  # [CHAT FIX 2]
                            "content": "Real upstream result mocked for the unit test.",  # [CHAT FIX 2]
                        }  # [CHAT FIX 2]
                    ]  # [CHAT FIX 2]
                },  # [CHAT FIX 2]
            )  # [CHAT FIX 2]
        ),  # [CHAT FIX 2]
    )  # [CHAT FIX 2]
    context, citations = await rag_engine.retrieve_context(
        query="What is the novel mechanism of Teclistamab in relapsed myeloma?",
        university_id="01a07664-7a69-7ce0-ad6a-b219462cbde3",
        match_count=2,
    )
    assert context is not None
    assert "External reference results" in context
    assert "not found in your course materials" not in context
    assert len(citations) > 0
    assert citations[0].confidence == "WEB_FALLBACK"
    assert citations[0].course_code == "WEB-REF"


# ------------------------------------------------------------------------------
# 10. Provider priority for grounded chat
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_grounded_chat_prefers_groq_when_both_providers_are_eligible(monkeypatch):
    engine = MultiTierLlmEngine()
    monkeypatch.setattr(engine, "gemini_key", "live-gemini-key")
    monkeypatch.setattr(engine, "groq_key", "live-groq-key")

    google = unittest.mock.AsyncMock()

    async def mock_groq_turn(*args, **kwargs):
        async def _stream():
            yield "Response from Groq."

        return [], _stream()

    monkeypatch.setattr(engine, "_call_gemma_turn", google)
    monkeypatch.setattr(engine, "_call_groq_turn", mock_groq_turn)

    events = []
    async for event_type, data, provider in engine.stream_agentic_chat(
        system_prompt="You are a clinical tutor.",
        user_message="Explain receptor downregulation.",
        enable_tools=False,
    ):
        events.append((event_type, data, provider))

    text_events = [e for e in events if e[0] == "text_chunk"]
    assert len(text_events) > 0
    assert text_events[0][2] == "groq"
    full_text = "".join(e[1]["token"] for e in text_events)
    assert full_text == "Response from Groq."
    google.assert_not_awaited()


async def test_answerer_can_reassess_evidence_but_cannot_export_course_context(monkeypatch):
    engine = MultiTierLlmEngine()
    monkeypatch.setattr(engine, "groq_key", "live-groq-key")
    course_citation = {
        "source_type": "document",
        "title": "Synthetic course notes",
        "snippet": "Course evidence",
    }
    dispatch = unittest.mock.AsyncMock(
        side_effect=[
            {"found_chunks": 1, "context": "Course evidence", "citations": [course_citation]},
            {"status": "privacy_blocked"},
        ]
    )
    monkeypatch.setattr(tool_engine, "dispatch_tool", dispatch)
    course_call = {
        "id": "lookup-1",
        "name": "rag_search",
        "arguments": {"query": "How does the course explain this?", "course_code": "OTHER"},
    }
    web_call = {
        "id": "lookup-2",
        "name": "web_search",
        "arguments": {"query": "Check the external evidence", "public_query": True},
    }

    async def answer():
        yield "The course explains the mechanism. I could not independently verify the claim."

    model = unittest.mock.AsyncMock(
        side_effect=[([course_call], None), ([web_call], None), ([], answer())]
    )
    monkeypatch.setattr(engine, "_call_groq_turn", model)
    events = [
        event
        async for event in engine.stream_agentic_chat(
            system_prompt="Explain what the evidence supports.",
            user_message="How does this fit with what we learned?",
            enable_tools=False,
            evidence_tools=frozenset({"rag_search", "web_search"}),
            course_code="SYN101",
            public_web_search=True,
            rag_threshold=0.65,
        )
    ]
    assert [call.args[0] for call in dispatch.await_args_list] == ["rag_search", "web_search"]
    assert dispatch.await_args_list[0].args[1]["course_code"] == "SYN101"
    assert dispatch.await_args_list[0].kwargs["rag_threshold"] == 0.65
    assert dispatch.await_args_list[1].kwargs["public_web_search"] is False
    citations = [
        item for event, data, _ in events if event == "evidence_citations" for item in data
    ]
    assert [citation.title for citation in citations] == ["Synthetic course notes"]
    assert any(event == "text_chunk" and "verify" in data["token"] for event, data, _ in events)


# ------------------------------------------------------------------------------
# 11. Multi-Tenant Cross-University Isolation Test
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_rag_cross_university_tenant_isolation(monkeypatch):  # [CHAT FIX 2]
    """Verify RAG retrieval cleanly enforces university tenant boundary."""
    uni_a = "01a07664-7a69-7ce0-ad6a-b219462cbde3"
    uni_b = "01a07664-7a69-7ce0-ad6a-b219462cbde4"

    from app.engines import rag as rag_module  # [CHAT FIX 2]

    async def fetch(sql, *args):  # [CHAT FIX 2]
        if "match_documents_hybrid" not in sql:  # [CHAT FIX 2]
            return []  # [CHAT FIX 2]
        assert "d.university_id = $5" in sql  # [CHAT FIX 2]
        assert "d.status = 'active'" in sql and "d.deleted_at IS NULL" in sql  # [CHAT FIX 2]
        return [  # [CHAT FIX 2]
            dict(  # [CHAT FIX 2]
                chunk_id=args[4],  # [CHAT FIX 2]
                document_id=args[4],  # [CHAT FIX 2]
                content=str(args[4]),  # [CHAT FIX 2]
                page_start=1,  # [CHAT FIX 2]
                page_end=1,  # [CHAT FIX 2]
                chunk_index=0,  # [CHAT FIX 2]
                dense_score=0.9,  # [CHAT FIX 2]
                fts_score=0.5,  # [CHAT FIX 2]
                trgm_score=0.5,  # [CHAT FIX 2]
                rrf_score=0.04,  # [CHAT FIX 2]
                segment_id=None,  # [CHAT FIX 2]
                bounding_box=None,  # [CHAT FIX 2]
                doc_title="Verified lecture",  # [CHAT FIX 2]
                course_code="PCL 401",  # [CHAT FIX 2]
            )  # [CHAT FIX 2]
        ]  # [CHAT FIX 2]

    @asynccontextmanager  # [CHAT FIX 2]
    async def connection():  # [CHAT FIX 2]
        yield unittest.mock.AsyncMock(  # [CHAT FIX 2]
            fetch=unittest.mock.AsyncMock(side_effect=fetch)  # [CHAT FIX 2]
        )  # [CHAT FIX 2]

    async def rerank(query, candidates, **kwargs):  # [CHAT FIX 2]
        return [dict(row, rerank_score=0.9) for row in candidates]  # [CHAT FIX 2]

    monkeypatch.setattr(rag_module, "get_db_connection", connection)  # [CHAT FIX 2]
    monkeypatch.setattr(rag_module.settings, "ENABLE_QUERY_EXPANSION", False)  # [CHAT FIX 2]
    monkeypatch.setattr(  # [CHAT FIX 2]
        rag_module.gemini_embedder,  # [CHAT FIX 2]
        "embed_batch",  # [CHAT FIX 2]
        unittest.mock.AsyncMock(return_value=[[0.0] * 1536]),  # [CHAT FIX 2]
    )  # [CHAT FIX 2]
    monkeypatch.setattr(rag_module.candidate_reranker, "rerank", rerank)  # [CHAT FIX 2]

    ctx_a, cits_a = await rag_engine.retrieve_context(
        query="Pharmacokinetics of digoxin in heart failure",
        university_id=uni_a,
    )
    ctx_b, cits_b = await rag_engine.retrieve_context(
        query="Pharmacokinetics of digoxin in heart failure",
        university_id=uni_b,
    )
    assert ctx_a is not None
    assert ctx_b is not None
    assert [citation.document_id for citation in cits_a] == [str(uuid.UUID(uni_a))]  # [CHAT FIX 2]
    assert [citation.document_id for citation in cits_b] == [str(uuid.UUID(uni_b))]  # [CHAT FIX 2]
