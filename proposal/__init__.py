"""
Proposal package (03-01–03-04): dashboard proposal spec, generation, persistence, and feedback.

Public API: generate_proposal, save_proposal, get_proposal, save_feedback, get_feedback.
"""

from proposal.contracts import proposal_spec_shape
from proposal.generator import ProposalNotReadyError, generate_proposal
from proposal.storage import get_feedback, get_proposal, save_feedback, save_proposal

__all__ = [
    "generate_proposal",
    "get_feedback",
    "get_proposal",
    "ProposalNotReadyError",
    "proposal_spec_shape",
    "save_feedback",
    "save_proposal",
]
