"""
Tests for the message system.
"""

import pytest

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from microsociety.messages import (
    Message,
    create_trade_offer,
    create_help_request,
    create_threat,
    create_alliance_invite,
    create_rumor,
)
from microsociety.constants import MessageType


class TestMessageCreation:
    """Tests for Message dataclass."""

    def test_message_creation(self):
        """Test creating a basic message."""
        message = Message(
            sender_id=1,
            receiver_id=2,
            message_type=MessageType.TRADE_OFFER,
            tick=10
        )
        
        assert message.sender_id == 1
        assert message.receiver_id == 2
        assert message.message_type == MessageType.TRADE_OFFER
        assert message.tick == 10
        assert message.read is False

    def test_message_with_content(self):
        """Test creating a message with content."""
        content = {'offer': 50, 'request': 30}
        message = Message(
            sender_id=1,
            receiver_id=2,
            message_type=MessageType.TRADE_OFFER,
            content=content,
            tick=5
        )
        
        assert message.content == content
        assert message.content['offer'] == 50

    def test_mark_message_read(self):
        """Test marking a message as read."""
        message = Message(
            sender_id=1,
            receiver_id=2,
            message_type=MessageType.HELP_REQUEST,
            tick=0
        )
        
        assert not message.read
        message.mark_read()
        assert message.read

    def test_message_string_representation(self):
        """Test the string representation of a message."""
        message = Message(
            sender_id=1,
            receiver_id=2,
            message_type=MessageType.THREAT,
            tick=0
        )
        
        string = str(message)
        
        assert "THREAT" in string
        assert "1" in string
        assert "2" in string


class TestTradeOffer:
    """Tests for trade offer message creation."""

    def test_create_trade_offer(self):
        """Test creating a trade offer message."""
        message = create_trade_offer(
            sender_id=1,
            receiver_id=2,
            offer_amount=50,
            request_amount=30,
            tick=10
        )
        
        assert message.sender_id == 1
        assert message.receiver_id == 2
        assert message.message_type == MessageType.TRADE_OFFER
        assert message.content['offer_amount'] == 50
        assert message.content['request_amount'] == 30
        assert message.tick == 10

    def test_trade_offer_content_structure(self):
        """Test that trade offer has correct content structure."""
        message = create_trade_offer(1, 2, 20, 15, 0)
        
        assert 'offer_amount' in message.content
        assert 'request_amount' in message.content


class TestHelpRequest:
    """Tests for help request message creation."""

    def test_create_help_request(self):
        """Test creating a help request message."""
        message = create_help_request(
            sender_id=1,
            receiver_id=2,
            reason="Under attack",
            urgency=8,
            tick=5
        )
        
        assert message.sender_id == 1
        assert message.receiver_id == 2
        assert message.message_type == MessageType.HELP_REQUEST
        assert message.content['reason'] == "Under attack"
        assert message.content['urgency'] == 8

    def test_help_request_urgency_capped(self):
        """Test that urgency is capped between 1 and 10."""
        message_high = create_help_request(1, 2, "test", 15, 0)
        message_low = create_help_request(1, 2, "test", -5, 0)
        
        assert message_high.content['urgency'] == 10
        assert message_low.content['urgency'] == 1


class TestThreat:
    """Tests for threat message creation."""

    def test_create_threat(self):
        """Test creating a threat message."""
        message = create_threat(
            sender_id=1,
            receiver_id=2,
            demand="resources",
            consequence="attack",
            tick=5
        )
        
        assert message.sender_id == 1
        assert message.receiver_id == 2
        assert message.message_type == MessageType.THREAT
        assert message.content['demand'] == "resources"
        assert message.content['consequence'] == "attack"

    def test_threat_with_no_demand(self):
        """Test creating a threat without a specific demand."""
        message = create_threat(1, 2, None, "will attack", 0)
        
        assert message.content['demand'] is None
        assert message.content['consequence'] == "will attack"


class TestAllianceInvite:
    """Tests for alliance invite message creation."""

    def test_create_alliance_invite(self):
        """Test creating an alliance invite message."""
        message = create_alliance_invite(
            sender_id=1,
            receiver_id=2,
            alliance_name="The Coalition",
            tick=10
        )
        
        assert message.sender_id == 1
        assert message.receiver_id == 2
        assert message.message_type == MessageType.ALLIANCE_INVITE
        assert message.content['alliance_name'] == "The Coalition"

    def test_alliance_invite_content_structure(self):
        """Test that alliance invite has correct content structure."""
        message = create_alliance_invite(1, 2, "Test Alliance", 0)
        
        assert 'alliance_name' in message.content


class TestRumor:
    """Tests for rumor message creation."""

    def test_create_rumor(self):
        """Test creating a rumor message."""
        message = create_rumor(
            sender_id=1,
            receiver_id=2,
            subject_id=3,
            rumor_type="negative",
            trust_modifier=-15.0,
            tick=5
        )
        
        assert message.sender_id == 1
        assert message.receiver_id == 2
        assert message.message_type == MessageType.RUMOR
        assert message.content['subject_id'] == 3
        assert message.content['rumor_type'] == "negative"
        assert message.content['trust_modifier'] == -15.0

    def test_rumor_positive(self):
        """Test creating a positive rumor."""
        message = create_rumor(1, 2, 3, "positive", 10.0, 0)
        
        assert message.content['rumor_type'] == "positive"
        assert message.content['trust_modifier'] > 0

    def test_rumor_neutral(self):
        """Test creating a neutral rumor."""
        message = create_rumor(1, 2, 3, "neutral", 0.0, 0)
        
        assert message.content['rumor_type'] == "neutral"
        assert message.content['trust_modifier'] == 0.0
