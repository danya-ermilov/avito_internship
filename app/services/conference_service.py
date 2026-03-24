from __future__ import annotations

from uuid import uuid4


class ConferenceService:
    def create_link(self, booking_id: str) -> str:
        return f'https://conference.local/{booking_id}-{uuid4()}'
