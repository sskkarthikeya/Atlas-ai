"""Shared types and interface for the AI providers."""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Message:
    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass
class AIResponse:
    text: str
    model: str
    provider: str


class AIProvider(ABC):
    name: str

    @abstractmethod
    async def generate(self, messages: list[Message]) -> AIResponse:
        """Send the conversation to the model and return its reply."""
