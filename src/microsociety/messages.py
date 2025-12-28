"""
Message system for agent communication.

Agents communicate exclusively via messages. This module defines the
Message dataclass and related utilities for the message-passing system.
"""

from dataclasses import dataclass, field
from typing import Any, Optional

from .constants import MessageType


@dataclass
class Message:
    """
    Represents a message sent between agents.
    
    Messages are the sole means of communication between agents in the
    simulation. They can be trade offers, help requests, threats, alliance
    invitations, or rumors about other agents.
    
    Attributes:
        sender_id: The unique identifier of the sending agent.
        receiver_id: The unique identifier of the intended recipient.
        message_type: The category of message (trade, help, threat, etc.).
        content: The payload of the message, varies by type.
        tick: The simulation tick when this message was created.
        read: Whether the recipient has processed this message.
    """
    sender_id: int
    receiver_id: int
    message_type: MessageType
    content: dict[str, Any] = field(default_factory=dict)
    tick: int = 0
    read: bool = False

    def mark_read(self) -> None:
        """Mark this message as having been read/processed."""
        self.read = True

    def __str__(self) -> str:
        """Return a human-readable string representation."""
        return (
            f"Message({self.message_type.name} from {self.sender_id} "
            f"to {self.receiver_id})"
        )


def create_trade_offer(
    sender_id: int,
    receiver_id: int,
    offer_amount: int,
    request_amount: int,
    tick: int
) -> Message:
    """
    Create a trade offer message.
    
    Args:
        sender_id: ID of the agent making the offer.
        receiver_id: ID of the agent receiving the offer.
        offer_amount: Resources the sender is willing to give.
        request_amount: Resources the sender wants in return.
        tick: Current simulation tick.
    
    Returns:
        A Message configured as a trade offer.
    """
    return Message(
        sender_id=sender_id,
        receiver_id=receiver_id,
        message_type=MessageType.TRADE_OFFER,
        content={
            'offer_amount': offer_amount,
            'request_amount': request_amount
        },
        tick=tick
    )


def create_help_request(
    sender_id: int,
    receiver_id: int,
    reason: str,
    urgency: int,
    tick: int
) -> Message:
    """
    Create a help request message.
    
    Args:
        sender_id: ID of the agent requesting help.
        receiver_id: ID of the agent being asked for help.
        reason: Description of why help is needed.
        urgency: Priority level (1-10, higher = more urgent).
        tick: Current simulation tick.
    
    Returns:
        A Message configured as a help request.
    """
    return Message(
        sender_id=sender_id,
        receiver_id=receiver_id,
        message_type=MessageType.HELP_REQUEST,
        content={
            'reason': reason,
            'urgency': min(10, max(1, urgency))
        },
        tick=tick
    )


def create_threat(
    sender_id: int,
    receiver_id: int,
    demand: Optional[str],
    consequence: str,
    tick: int
) -> Message:
    """
    Create a threat message.
    
    Args:
        sender_id: ID of the threatening agent.
        receiver_id: ID of the threatened agent.
        demand: What the sender wants (optional).
        consequence: What will happen if demand is not met.
        tick: Current simulation tick.
    
    Returns:
        A Message configured as a threat.
    """
    return Message(
        sender_id=sender_id,
        receiver_id=receiver_id,
        message_type=MessageType.THREAT,
        content={
            'demand': demand,
            'consequence': consequence
        },
        tick=tick
    )


def create_alliance_invite(
    sender_id: int,
    receiver_id: int,
    alliance_name: str,
    tick: int
) -> Message:
    """
    Create an alliance invitation message.
    
    Args:
        sender_id: ID of the agent sending the invite.
        receiver_id: ID of the agent being invited.
        alliance_name: Proposed name for the alliance.
        tick: Current simulation tick.
    
    Returns:
        A Message configured as an alliance invitation.
    """
    return Message(
        sender_id=sender_id,
        receiver_id=receiver_id,
        message_type=MessageType.ALLIANCE_INVITE,
        content={
            'alliance_name': alliance_name
        },
        tick=tick
    )


def create_rumor(
    sender_id: int,
    receiver_id: int,
    subject_id: int,
    rumor_type: str,
    trust_modifier: float,
    tick: int
) -> Message:
    """
    Create a rumor message about a third party.
    
    Args:
        sender_id: ID of the agent spreading the rumor.
        receiver_id: ID of the agent receiving the rumor.
        subject_id: ID of the agent the rumor is about.
        rumor_type: Category of rumor ('positive', 'negative', 'neutral').
        trust_modifier: Suggested trust change for the subject.
        tick: Current simulation tick.
    
    Returns:
        A Message configured as a rumor.
    """
    return Message(
        sender_id=sender_id,
        receiver_id=receiver_id,
        message_type=MessageType.RUMOR,
        content={
            'subject_id': subject_id,
            'rumor_type': rumor_type,
            'trust_modifier': trust_modifier
        },
        tick=tick
    )
