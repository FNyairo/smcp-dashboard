# smcp_analysis/tests/test_graph_engine.py

import pytest
import asyncio
from typing import Dict, List
from smcp_analysis.graph_engine import (
    GraphEngine, Session, Exchange, Turn, SpeakerRole,
    RiskTier, Violation, RuleType, RuleCategory
)
from smcp_analysis.preprocessor.exchange_segmenter import TranscriptToSession

# ============================================================================
# TEST FIXTURES
# ============================================================================

@pytest.fixture
def sample_session() -> Session:
    """Create a sample session with a complete exchange"""
    session = Session(id="test_session")
    exchange = Exchange(id=1)
    
    turn1 = Turn(
        id=1,
        exchange_id=1,
        speaker_id="vts_1",
        speaker_role=SpeakerRole.VTS,
        content="VTS Centre to MV Seabass, this is VTS Centre. INSTRUCTION. Alter course to 270. Over.",
        timestamp=0,
        is_opening_turn=True,
        is_closing_turn=False,
        contains_question=False,
        word_count=15,
        message_marker="INSTRUCTION"
    )
    exchange.turns.append(turn1)
    
    turn2 = Turn(
        id=2,
        exchange_id=1,
        speaker_id="vessel_1",
        speaker_role=SpeakerRole.VESSEL,
        content="Wilco.",
        timestamp=1,
        is_opening_turn=False,
        is_closing_turn=True,
        is_response_to=1,
        contains_question=False,
        word_count=1,
        message_marker=None
    )
    exchange.turns.append(turn2)
    exchange.is_complete = True
    session.exchanges.append(exchange)
    return session


@pytest.fixture
def sample_transcript() -> str:
    """Raw transcript for integration testing"""
    return """
    [VTS] VTS Centre to MV Seabass, this is VTS Centre. INSTRUCTION. Alter course to 270. Over.
    [Vessel] Wilco.
    """


# ============================================================================
# TEST: LEXICAL RULES
# ============================================================================

class TestLexicalRules:
    """Test all lexical rules (current turn only)"""
    
    @pytest.mark.asyncio
    async def test_question_marker(self):
        """Test R5: Question marker"""
        engine = GraphEngine()
        session = Session(id="test")
        exchange = Exchange(id=1)
        
        # Test proper use
        turn = Turn(
            id=1, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="QUESTION. What is your ETA?",
            timestamp=0, word_count=5,
            is_opening_turn=True
        )
        exchange.turns.append(turn)
        session.exchanges.append(exchange)
        
        node = engine.nodes["R5"]
        violations = await node.evaluate(turn, session)
        assert len(violations) == 0, "Proper QUESTION marker should not be flagged"
        
        # Test improper use (no marker)
        turn2 = Turn(
            id=2, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="What is your ETA?",
            timestamp=1, word_count=4,
            is_opening_turn=False
        )
        exchange.turns.append(turn2)
        
        violations = await node.evaluate(turn2, session)
        assert len(violations) == 1, "Missing QUESTION marker should be flagged"
        assert violations[0].variable_name == "Question"
        assert violations[0].risk_tier == RiskTier.HIGH
        assert "QUESTION" in violations[0].expected_text
    
    @pytest.mark.asyncio
    async def test_warning_marker(self):
        """Test R11: Warning marker"""
        engine = GraphEngine()
        session = Session(id="test")
        exchange = Exchange(id=1)
        
        # Test proper use
        turn = Turn(
            id=1, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="WARNING. Shallow water ahead.",
            timestamp=0, word_count=4,
            is_opening_turn=True
        )
        exchange.turns.append(turn)
        session.exchanges.append(exchange)
        
        node = engine.nodes["R11"]
        violations = await node.evaluate(turn, session)
        assert len(violations) == 0, "Proper WARNING marker should not be flagged"
        
        # Test improper use (no marker)
        turn2 = Turn(
            id=2, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="Shallow water ahead.",
            timestamp=1, word_count=3,
            is_opening_turn=False
        )
        exchange.turns.append(turn2)
        
        violations = await node.evaluate(turn2, session)
        assert len(violations) == 1, "Missing WARNING marker should be flagged"
        assert violations[0].variable_name == "Warning"
        assert violations[0].risk_tier == RiskTier.CRITICAL
        assert "WARNING" in violations[0].expected_text
    
    @pytest.mark.asyncio
    async def test_modal_verbs(self):
        """Test R16: Modal verbs"""
        engine = GraphEngine()
        session = Session(id="test")
        exchange = Exchange(id=1)
        node = engine.nodes["R16"]
        
        # Test ambiguous modal
        turn = Turn(
            id=1, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="You should anchor in anchorage B3.",
            timestamp=0, word_count=6,
            is_opening_turn=True
        )
        exchange.turns.append(turn)
        session.exchanges.append(exchange)
        
        violations = await node.evaluate(turn, session)
        assert len(violations) == 1, "SHOULD should be flagged"
        assert "should" in violations[0].actual_text
        
        # Test acceptable modal (WILL)
        turn2 = Turn(
            id=2, exchange_id=1,
            speaker_id="vessel_1", speaker_role=SpeakerRole.VESSEL,
            content="I will alter course to 270.",
            timestamp=1, word_count=6,
            is_opening_turn=False
        )
        exchange.turns.append(turn2)
        
        violations = await node.evaluate(turn2, session)
        assert len(violations) == 0, "WILL should NOT be flagged as ambiguous"


# ============================================================================
# TEST: EXCHANGE RULES
# ============================================================================

class TestExchangeRules:
    """Test all exchange-level rules (preceding turn context)"""
    
    @pytest.mark.asyncio
    async def test_read_back_instruction(self):
        """Test R23: Read back instructions"""
        engine = GraphEngine()
        session = Session(id="test")
        exchange = Exchange(id=1)
        node = engine.nodes["R23"]
        
        # Test proper readback
        turn1 = Turn(
            id=1, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="INSTRUCTION. Alter course to 270. Over.",
            timestamp=0, word_count=6,
            is_opening_turn=True,
            message_marker="INSTRUCTION"
        )
        exchange.turns.append(turn1)
        
        turn2 = Turn(
            id=2, exchange_id=1,
            speaker_id="vessel_1", speaker_role=SpeakerRole.VESSEL,
            content="Received. I will alter course to 270.",
            timestamp=1, word_count=6,
            is_opening_turn=False,
            is_response_to=1,
            has_readback=True
        )
        exchange.turns.append(turn2)
        session.exchanges.append(exchange)
        
        violations = await node.evaluate_with_context(turn2, turn1, session)
        assert len(violations) == 0, "Proper readback should not be flagged"
        
        # Test improper readback (bare "Wilco")
        exchange2 = Exchange(id=2)
        turn3 = Turn(
            id=3, exchange_id=2,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="INSTRUCTION. Alter course to 270. Over.",
            timestamp=2, word_count=6,
            is_opening_turn=True,
            message_marker="INSTRUCTION"
        )
        exchange2.turns.append(turn3)
        
        turn4 = Turn(
            id=4, exchange_id=2,
            speaker_id="vessel_1", speaker_role=SpeakerRole.VESSEL,
            content="Wilco.",
            timestamp=3, word_count=1,
            is_opening_turn=False,
            is_response_to=3,
            has_readback=False
        )
        exchange2.turns.append(turn4)
        session.exchanges.append(exchange2)
        
        violations = await node.evaluate_with_context(turn4, turn3, session)
        assert len(violations) == 1, "Bare 'Wilco' should be flagged"
        assert violations[0].variable_name == "Read back instructions"
        assert violations[0].risk_tier == RiskTier.CRITICAL
    
    @pytest.mark.asyncio
    async def test_say_again(self):
        """Test R26: Say again"""
        engine = GraphEngine()
        session = Session(id="test")
        exchange = Exchange(id=1)
        node = engine.nodes["R26"]
        
        # Test proper use
        turn1 = Turn(
            id=1, exchange_id=1,
            speaker_id="vessel_1", speaker_role=SpeakerRole.VESSEL,
            content="Say again your last instruction.",
            timestamp=0, word_count=5,
            is_opening_turn=True
        )
        exchange.turns.append(turn1)
        session.exchanges.append(exchange)
        
        violations = await node.evaluate_with_context(turn1, None, session)
        assert len(violations) == 0, "Proper SAY AGAIN should not be flagged"
        
        # Test improper use
        exchange2 = Exchange(id=2)
        turn2 = Turn(
            id=2, exchange_id=2,
            speaker_id="vessel_1", speaker_role=SpeakerRole.VESSEL,
            content="Repeat your last instruction.",
            timestamp=1, word_count=4,
            is_opening_turn=True
        )
        exchange2.turns.append(turn2)
        session.exchanges.append(exchange2)
        
        violations = await node.evaluate_with_context(turn2, None, session)
        assert len(violations) == 1, "REPEAT as request should be flagged"
        assert "SAY AGAIN" in violations[0].expected_text
    
    @pytest.mark.asyncio
    async def test_understood(self):
        """Test R28: Bare Understood"""
        engine = GraphEngine()
        session = Session(id="test")
        exchange = Exchange(id=1)
        node = engine.nodes["R28"]
        
        # Create preceding instruction
        turn1 = Turn(
            id=1, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="INSTRUCTION. Alter course to 270. Over.",
            timestamp=0, word_count=6,
            is_opening_turn=True,
            message_marker="INSTRUCTION"
        )
        exchange.turns.append(turn1)
        
        # Test bare "Understood"
        turn2 = Turn(
            id=2, exchange_id=1,
            speaker_id="vessel_1", speaker_role=SpeakerRole.VESSEL,
            content="Understood.",
            timestamp=1, word_count=1,
            is_opening_turn=False,
            is_response_to=1
        )
        exchange.turns.append(turn2)
        session.exchanges.append(exchange)
        
        violations = await node.evaluate_with_context(turn2, turn1, session)
        assert len(violations) == 1, "Bare Understood should be flagged"
        assert violations[0].variable_name == "Understood"
        assert "readback" in violations[0].recommendation.lower()
    
    @pytest.mark.asyncio
    async def test_this_is(self):
        """Test R2: This is (only on opening calls)"""
        engine = GraphEngine()
        session = Session(id="test")
        exchange = Exchange(id=1)
        node = engine.nodes["R2"]
        
        # Opening turn with "This is" → OK
        turn1 = Turn(
            id=1, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="MV Seabass, this is VTS Centre. Over.",
            timestamp=0, word_count=7,
            is_opening_turn=True
        )
        exchange.turns.append(turn1)
        
        violations = await node.evaluate_with_context(turn1, None, session)
        assert len(violations) == 0, "Opening call with This is is OK"
        
        # Continuation turn with "This is" → advisory
        turn2 = Turn(
            id=2, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="This is VTS Centre. Reduce speed. Over.",
            timestamp=1, word_count=6,
            is_opening_turn=False
        )
        exchange.turns.append(turn2)
        
        violations = await node.evaluate_with_context(turn2, turn1, session)
        assert len(violations) == 1, "Continuation with This is should be advisory"
        assert violations[0].risk_tier == RiskTier.ADVISORY
    
    @pytest.mark.asyncio
    async def test_over_out(self):
        """Test R3 and R4: Over vs Out"""
        engine = GraphEngine()
        session = Session(id="test")
        exchange = Exchange(id=1)
        over_node = engine.nodes["R3"]
        out_node = engine.nodes["R4"]
        
        # Turn expecting reply with OVER → OK
        turn1 = Turn(
            id=1, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="What is your ETA? Over.",
            timestamp=0, word_count=5,
            is_opening_turn=True,
            contains_question=True
        )
        exchange.turns.append(turn1)
        
        violations = await over_node.evaluate_with_context(turn1, None, session)
        assert len(violations) == 0, "OVER on question is correct"
        
        # Turn expecting reply without OVER → violation
        turn2 = Turn(
            id=2, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="What is your ETA?",
            timestamp=1, word_count=4,
            is_opening_turn=False,
            contains_question=True
        )
        exchange.turns.append(turn2)
        
        violations = await over_node.evaluate_with_context(turn2, None, session)
        assert len(violations) == 1, "Missing OVER should be flagged"
        
        # Closing turn with OVER instead of OUT → advisory
        exchange2 = Exchange(id=2)
        turn3 = Turn(
            id=3, exchange_id=2,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="I will call you later. Over.",
            timestamp=2, word_count=5,
            is_opening_turn=True,
            is_closing_turn=True
        )
        exchange2.turns.append(turn3)
        exchange2.is_complete = True
        session.exchanges.append(exchange2)
        
        violations = await out_node.evaluate_with_context(turn3, None, session)
        assert len(violations) == 1, "OVER on closing turn should be advisory"
        assert violations[0].risk_tier == RiskTier.ADVISORY


# ============================================================================
# TEST: GRAPH ENGINE INTEGRATION
# ============================================================================

class TestGraphEngine:
    """Test the full graph engine integration"""
    
    @pytest.mark.asyncio
    async def test_full_session_with_mixed_content(self):
        """Test a complete session with multiple exchanges"""
        engine = GraphEngine()
        
        # Create a session with multiple exchanges
        session = Session(id="mixed_test")
        
        # Exchange 1: Proper exchange
        ex1 = Exchange(id=1)
        t1 = Turn(id=1, exchange_id=1, speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
                  content="MV Seabass, this is VTS Centre. INSTRUCTION. Alter course to 270. Over.",
                  timestamp=0, word_count=11, is_opening_turn=True, message_marker="INSTRUCTION")
        t2 = Turn(id=2, exchange_id=1, speaker_id="vessel_1", speaker_role=SpeakerRole.VESSEL,
                  content="Received. I will alter course to 270. Out.",
                  timestamp=1, word_count=7, is_closing_turn=True, is_response_to=1)
        ex1.turns.extend([t1, t2])
        ex1.is_complete = True
        session.exchanges.append(ex1)
        
        # Exchange 2: Problematic exchange (no OVER, bare Understood)
        ex2 = Exchange(id=2)
        t3 = Turn(id=3, exchange_id=2, speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
                  content="What is your ETA?", timestamp=2, word_count=4, is_opening_turn=True,
                  contains_question=True)
        t4 = Turn(id=4, exchange_id=2, speaker_id="vessel_1", speaker_role=SpeakerRole.VESSEL,
                  content="Understood.", timestamp=3, word_count=1, is_closing_turn=True, is_response_to=3)
        ex2.turns.extend([t3, t4])
        ex2.is_complete = True
        session.exchanges.append(ex2)
        
        # Run the full engine
        results = await engine.evaluate_session(session)
        
        # Should find violations
        assert len(results["violations"]) > 0, "Should find violations in the problematic exchange"
        
        # Check for specific violations
        violation_names = [v.variable_name for v in results["violations"]]
        
        # Check for OVER violation (missing on question)
        assert any("Over" in v for v in violation_names), "Should flag missing OVER"
        
        # Check for Understood violation
        assert any("Understood" in v for v in violation_names), "Should flag bare Understood"
    
    @pytest.mark.asyncio
    async def test_escalation(self):
        """Test critical tier escalation"""
        engine = GraphEngine()
        session = Session(id="escalation_test")
        
        # Create an exchange with a critical violation
        exchange = Exchange(id=1)
        t1 = Turn(id=1, exchange_id=1, speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
                  content="INSTRUCTION. Alter course to 270. Over.",
                  timestamp=0, word_count=6, is_opening_turn=True, message_marker="INSTRUCTION")
        t2 = Turn(id=2, exchange_id=1, speaker_id="vessel_1", speaker_role=SpeakerRole.VESSEL,
                  content="Ok.", timestamp=1, word_count=1, is_closing_turn=True, is_response_to=1)
        exchange.turns.extend([t1, t2])
        exchange.is_complete = True
        session.exchanges.append(exchange)
        
        results = await engine.evaluate_session(session)
        
        # Should escalate
        assert results["escalated"] is True, "Critical violation should trigger escalation"
        assert "critical_violations" in results, "Should list critical violations"
        assert len(results["critical_violations"]) > 0, "Should have at least one critical violation"


# ============================================================================
# TEST: PRE-PROCESSOR INTEGRATION
# ============================================================================

class TestPreprocessor:
    """Test the transcript preprocessor with the graph engine"""
    
    def test_exchange_segmentation(self):
        """Test that raw transcript is properly segmented"""
        transcript = """
        [VTS] VTS Centre to MV Seabass, this is VTS Centre. INSTRUCTION. Alter course to 270. Over.
        [Vessel] Received. I will alter course to 270. Out.
        [VTS] QUESTION. What is your ETA? Over.
        [Vessel] ANSWER. My ETA is 12.30. Out.
        """
        
        converter = TranscriptToSession()
        session = converter.convert(transcript)
        
        assert len(session.exchanges) >= 1, "Should have at least one exchange"
        assert len(session.exchanges[0].turns) == 2, "First exchange should have 2 turns"
        
        # Check that turns are properly marked
        exchange = session.exchanges[0]
        assert exchange.turns[0].is_opening_turn is True, "First turn should be opening"
        assert exchange.turns[0].message_marker == "INSTRUCTION", "Should detect instruction marker"
        assert exchange.turns[1].is_closing_turn is True, "Second turn should be closing"
        assert exchange.turns[1].speaker_role == SpeakerRole.VESSEL, "Should identify vessel"
    
    @pytest.mark.asyncio
    async def test_end_to_end(self):
        """Test the full pipeline: transcript → session → graph → violations"""
        transcript = """
        [VTS] VTS Centre to MV Seabass, this is VTS Centre. INSTRUCTION. Alter course to 270. Over.
        [Vessel] Wilco.
        """
        
        converter = TranscriptToSession()
        session = converter.convert(transcript)
        
        engine = GraphEngine()
        results = await engine.evaluate_session(session)
        
        # Should find violations
        assert len(results["violations"]) > 0, "Should find violations in the transcript"
        
        # Should find readback instruction violation
        violation_names = [v.variable_name for v in results["violations"]]
        assert any("Read back instructions" in v for v in violation_names), "Should flag missing readback"


# ============================================================================
# TEST: EDGE CASES
# ============================================================================

class TestEdgeCases:
    """Test edge cases and boundary conditions"""
    
    @pytest.mark.asyncio
    async def test_empty_transcript(self):
        """Test handling of empty transcripts"""
        engine = GraphEngine()
        session = Session(id="empty_test")
        
        results = await engine.evaluate_session(session)
        
        assert results["escalated"] is False
        assert len(results["violations"]) == 0
    
    @pytest.mark.asyncio
    async def test_single_turn_exchange(self):
        """Test handling of single-turn exchanges (no response)"""
        engine = GraphEngine()
        session = Session(id="single_test")
        exchange = Exchange(id=1)
        
        turn = Turn(
            id=1, exchange_id=1,
            speaker_id="vts_1", speaker_role=SpeakerRole.VTS,
            content="This is VTS Centre. All ships, information. Fog expected. Out.",
            timestamp=0, word_count=10,
            is_opening_turn=True,
            is_closing_turn=True
        )
        exchange.turns.append(turn)
        exchange.is_complete = True
        session.exchanges.append(exchange)
        
        results = await engine.evaluate_session(session)
        
        # Should not crash
        # Some violations may still be found (e.g., no addressee)
        assert "violations" in results
    
    @pytest.mark.asyncio
    async def test_multiple_exchanges(self):
        """Test handling of multiple exchanges in one session"""
        engine = GraphEngine()
        session = Session(id="multi_test")
        
        for i in range(3):
            exchange = Exchange(id=i+1)
            t1 = Turn(
                id=i*2+1, exchange_id=i+1,
                speaker_id=f"vts_{i+1}", speaker_role=SpeakerRole.VTS,
                content=f"VTS Centre to MV Seabass, this is VTS Centre. INFORMATION. Weather is good. Over.",
                timestamp=i*2, word_count=12,
                is_opening_turn=True,
                message_marker="INFORMATION"
            )
            exchange.turns.append(t1)
            t2 = Turn(
                id=i*2+2, exchange_id=i+1,
                speaker_id="vessel_1", speaker_role=SpeakerRole.VESSEL,
                content=f"Received. Out.",
                timestamp=i*2+1, word_count=2,
                is_closing_turn=True,
                is_response_to=i*2+1
            )
            exchange.turns.append(t2)
            exchange.is_complete = True
            session.exchanges.append(exchange)
        
        results = await engine.evaluate_session(session)
        
        # Should find some violations (bare "Received" without content)
        violation_names = [v.variable_name for v in results["violations"]]
        assert any("Received" in v for v in violation_names), "Should flag bare Received"


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])