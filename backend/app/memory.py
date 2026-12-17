
import re
from typing import Any

from .config import (
    HINDSIGHT_API_KEY,
    HINDSIGHT_BASE_URL,
    HINDSIGHT_BANK_ID,
)


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s-]", "", text)
    return text.strip()


def failure_ids(text: str) -> set[str]:
    return set(re.findall(r"FAIL-[A-Z0-9]+", text.upper()))


def similar_memory(a: str, b: str) -> bool:
    """Compare memories without merging distinct incidents."""

    ids_a = failure_ids(a)
    ids_b = failure_ids(b)

    if ids_a and ids_b and ids_a != ids_b:
        return False

    words_a = set(normalize_text(a).split())
    words_b = set(normalize_text(b).split())

    if not words_a or not words_b:
        return False

    intersection = len(words_a & words_b)
    union = len(words_a | words_b)

    jaccard = intersection / union
    containment = intersection / min(len(words_a), len(words_b))

    return jaccard >= 0.75 or containment >= 0.90


class MemoryService:

    def __init__(self):
        self.client = None
        self.error = ""
        self.initialized = False

        if HINDSIGHT_API_KEY:
            try:
                from hindsight_client import Hindsight

                self.client = Hindsight(
                    base_url=HINDSIGHT_BASE_URL,
                    api_key=HINDSIGHT_API_KEY,
                )

            except Exception as e:
                self.error = f"Client initialization failed: {e}"

    async def initialize(self):
        if not self.client:
            self.error = "Hindsight client is not configured."
            return

        try:
            await self.client.acreate_bank(
                bank_id=HINDSIGHT_BANK_ID,
                name="AgentTrace Fleet Failure Memory",
                background=(
                    "Human-approved multi-agent workflow failures, "
                    "execution evidence, and corrective lessons. "
                    "Lessons should be reused by relevant agent roles "
                    "and failure scenarios."
                ),
            )

            self.initialized = True
            self.error = ""

        except Exception as e:
            msg = str(e).lower()

            if any(
                key in msg
                for key in ("already exists", "409", "conflict")
            ):
                self.initialized = True
                self.error = ""
            else:
                self.initialized = False
                self.error = f"Bank initialization failed: {e}"

    @property
    def configured(self):
        return self.client is not None

    def recall(
        self,
        agent: str,
        query: str,
        limit: int = 5,
    ) -> list[str]:

        if not self.client or not self.initialized:
            self.error = "Hindsight is not initialized."
            return []

        try:
            result = self.client.recall(
                bank_id=HINDSIGHT_BANK_ID,
                query=(
                    f"Agent role: {agent}. "
                    f"Retrieve relevant human-approved lessons. "
                    f"{query}"
                ),
            )

            rows = getattr(result, "results", []) or []

            unique = []

            for item in rows:
                value = getattr(item, "text", item)
                text = str(value).strip()

                if not text:
                    continue

                if any(
                    normalize_text(text) == normalize_text(existing)
                    or similar_memory(text, existing)
                    for existing in unique
                ):
                    continue

                unique.append(text)

                if len(unique) >= limit:
                    break

            self.error = ""
            return unique

        except Exception as e:
            self.error = f"Recall failed: {e}"
            return []

    def retain(
        self,
        content: str,
        context: str,
        metadata: dict[str, Any],
    ):

        if not self.client or not self.initialized:
            self.error = (
                "Hindsight bank is not initialized. "
                "Check API credentials and startup logs."
            )
            raise RuntimeError(self.error)

        fid = str(metadata.get("failure_id", "")).strip()

        # Best-effort Hindsight-side duplicate check.
        if fid:
            existing = self.recall(
                agent="failure_memory",
                query=(
                    f"Find the previously retained incident "
                    f"with exact failure ID {fid}."
                ),
                limit=20,
            )

            already_retained = any(
                fid.upper() in failure_ids(item)
                for item in existing
            )

            if already_retained:
                self.error = ""
                return {
                    "status": "already_retained",
                    "failure_id": fid,
                }

        try:
            result = self.client.retain(
                bank_id=HINDSIGHT_BANK_ID,
                content=content,
                context=context,
                metadata=metadata,
            )

            self.error = ""

            return {
                "status": "retained",
                "failure_id": fid or None,
                "result": str(result),
            }

        except Exception as e:
            self.error = f"Retain failed: {e}"
            raise

    def reflect(self, query: str) -> str:

        if not self.client or not self.initialized:
            self.error = "Hindsight bank is not initialized."
            return self.error

        try:
            result = self.client.reflect(
                bank_id=HINDSIGHT_BANK_ID,
                query=query,
            )

            self.error = ""
            return str(getattr(result, "text", result))

        except Exception as e:
            self.error = f"Reflect failed: {e}"
            return f"Reflect unavailable: {e}"


memory = MemoryService()
