"""
Decision engine for MicroSociety.

This module orchestrates agent decision-making, routing decisions through
role-specific behavior modules.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from ..constants import ActionType, AgentRole, MessageType
from ..agents.farmer import FarmerBehavior
from ..agents.trader import TraderBehavior
from ..agents.warrior import WarriorBehavior
from ..agents.leader import LeaderBehavior
from ..messages import (
    create_trade_offer,
    create_help_request,
    create_threat,
    create_alliance_invite,
    create_rumor,
    Message,
)

if TYPE_CHECKING:
    from ..agents.base import Agent
    from ..world import World


class DecisionEngine:
    """
    Orchestrates agent decision-making for the simulation.
    
    The decision engine routes each agent's decision through the appropriate
    role-specific behavior module. It also handles action execution and
    message delivery.
    """

    def __init__(self, world: World):
        """
        Initialize the decision engine.
        
        Args:
            world: The simulation world.
        """
        self._world = world

    def get_agent_decision(
        self,
        agent: Agent
    ) -> tuple[ActionType, Optional[dict]]:
        """
        Get the decision for an agent based on their role.
        
        Args:
            agent: The agent making a decision.
        
        Returns:
            Tuple of (action_type, action_params).
        """
        if not agent.is_alive:
            return (ActionType.DO_NOTHING, None)
        
        # Route to role-specific behavior
        if agent.role == AgentRole.FARMER:
            return FarmerBehavior.decide_action(agent, self._world)
        elif agent.role == AgentRole.TRADER:
            return TraderBehavior.decide_action(agent, self._world)
        elif agent.role == AgentRole.WARRIOR:
            return WarriorBehavior.decide_action(agent, self._world)
        elif agent.role == AgentRole.LEADER:
            return LeaderBehavior.decide_action(agent, self._world)
        else:
            # Fallback to base behavior
            return agent.decide_action(self._world)

    def process_agent_inbox(self, agent: Agent) -> list[tuple[int, float]]:
        """
        Process an agent's inbox using role-specific message handling.
        
        Args:
            agent: The agent whose inbox to process.
        
        Returns:
            List of (agent_id, trust_change) tuples.
        """
        trust_changes = []
        
        for message in agent.get_unread_messages():
            change = self._process_message_for_role(agent, message)
            if change != 0:
                trust_changes.append((message.sender_id, change))
            message.mark_read()
        
        return trust_changes

    def _process_message_for_role(
        self,
        agent: Agent,
        message: Message
    ) -> float:
        """Process a message using role-specific behavior.

        Routes message processing to the appropriate behavior module based
        on the agent's role.

        Args:
            agent: The agent receiving the message.
            message: The message to process.

        Returns:
            The trust change value resulting from processing the message.
        """
        if agent.role == AgentRole.FARMER:
            return FarmerBehavior.process_message(agent, message, self._world)
        elif agent.role == AgentRole.TRADER:
            return TraderBehavior.process_message(agent, message, self._world)
        elif agent.role == AgentRole.WARRIOR:
            return WarriorBehavior.process_message(agent, message, self._world)
        elif agent.role == AgentRole.LEADER:
            return LeaderBehavior.process_message(agent, message, self._world)
        else:
            return agent._process_message(message, self._world)

    def create_message_from_params(
        self,
        sender: Agent,
        params: dict,
        tick: int
    ) -> Optional[Message]:
        """
        Create a message from action parameters.
        
        Args:
            sender: The agent sending the message.
            params: The action parameters containing message details.
            tick: The current simulation tick.
        
        Returns:
            A Message object, or None if params are invalid.
        """
        msg_type = params.get('message_type')
        target_id = params.get('target_id')
        
        if msg_type is None or target_id is None:
            return None
        
        if msg_type == MessageType.TRADE_OFFER:
            return create_trade_offer(
                sender_id=sender.id,
                receiver_id=target_id,
                offer_amount=params.get('offer_amount', 10),
                request_amount=params.get('request_amount', 10),
                tick=tick
            )
        elif msg_type == MessageType.HELP_REQUEST:
            return create_help_request(
                sender_id=sender.id,
                receiver_id=target_id,
                reason=params.get('reason', 'Need assistance'),
                urgency=params.get('urgency', 5),
                tick=tick
            )
        elif msg_type == MessageType.THREAT:
            return create_threat(
                sender_id=sender.id,
                receiver_id=target_id,
                demand=params.get('demand'),
                consequence=params.get('consequence', 'unspecified'),
                tick=tick
            )
        elif msg_type == MessageType.ALLIANCE_INVITE:
            return create_alliance_invite(
                sender_id=sender.id,
                receiver_id=target_id,
                alliance_name=params.get('alliance_name', f'Alliance_{sender.id}'),
                tick=tick
            )
        elif msg_type == MessageType.RUMOR:
            return create_rumor(
                sender_id=sender.id,
                receiver_id=target_id,
                subject_id=params.get('subject_id', 0),
                rumor_type=params.get('rumor_type', 'neutral'),
                trust_modifier=params.get('trust_modifier', 0.0),
                tick=tick
            )
        
        return None
