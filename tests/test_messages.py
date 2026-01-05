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
        """Test creating a basic message.

        Verifies that a Message can be created with required fields and
        that default values are set correctly.
        """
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
        """Test creating a message with content.

        Verifies that a Message can include custom content dictionary
        and that the content is accessible after creation.
        """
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
        """Test marking a message as read.

        Verifies that the mark_read method updates the read status
        from False to True.
        """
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
        """Test the string representation of a message.

        Verifies that the __str__ method returns a string containing
        key message information like type and sender/receiver IDs.
        """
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
        """Test creating a trade offer message.

        Verifies that create_trade_offer returns a properly structured
        Message with TRADE_OFFER type and correct content fields.
        """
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
        """Test that trade offer has correct content structure.

        Verifies that the content dictionary contains the required
        keys for a trade offer: offer_amount and request_amount.
        """
        message = create_trade_offer(1, 2, 20, 15, 0)
        
        assert 'offer_amount' in message.content
        assert 'request_amount' in message.content


class TestHelpRequest:
    """Tests for help request message creation."""

    def test_create_help_request(self):
        """Test creating a help request message.

        Verifies that create_help_request returns a properly structured
        Message with HELP_REQUEST type, reason, and urgency fields.
        """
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
        """Test that urgency is capped between 1 and 10.

        Verifies that urgency values outside the valid range are
        clamped to the minimum (1) or maximum (10) allowed values.
        """
        message_high = create_help_request(1, 2, "test", 15, 0)
        message_low = create_help_request(1, 2, "test", -5, 0)
        
        assert message_high.content['urgency'] == 10
        assert message_low.content['urgency'] == 1


class TestThreat:
    """Tests for threat message creation."""

    def test_create_threat(self):
        """Test creating a threat message.

        Verifies that create_threat returns a properly structured
        Message with THREAT type, demand, and consequence fields.
        """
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
        """Test creating a threat without a specific demand.

        Verifies that a threat can be created with None as the demand
        while still specifying a consequence.
        """
        message = create_threat(1, 2, None, "will attack", 0)
        
        assert message.content['demand'] is None
        assert message.content['consequence'] == "will attack"


class TestAllianceInvite:
    """Tests for alliance invite message creation."""

    def test_create_alliance_invite(self):
        """Test creating an alliance invite message.

        Verifies that create_alliance_invite returns a properly structured
        Message with ALLIANCE_INVITE type and alliance_name field.
        """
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
        """Test that alliance invite has correct content structure.

        Verifies that the content dictionary contains the required
        key for an alliance invite: alliance_name.
        """
        message = create_alliance_invite(1, 2, "Test Alliance", 0)
        
        assert 'alliance_name' in message.content


class TestRumor:
    """Tests for rumor message creation."""

    def test_create_rumor(self):
        """Test creating a rumor message.

        Verifies that create_rumor returns a properly structured Message
        with RUMOR type, subject_id, rumor_type, and trust_modifier fields.
        """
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
        """Test creating a positive rumor.

        Verifies that a rumor with positive type has a positive
        trust_modifier value.
        """
        message = create_rumor(1, 2, 3, "positive", 10.0, 0)
        
        assert message.content['rumor_type'] == "positive"
        assert message.content['trust_modifier'] > 0

    def test_rumor_neutral(self):
        """Test creating a neutral rumor.

        Verifies that a rumor with neutral type has a zero
        trust_modifier value.
        """
        message = create_rumor(1, 2, 3, "neutral", 0.0, 0)
        
        assert message.content['rumor_type'] == "neutral"
        assert message.content['trust_modifier'] == 0.0
