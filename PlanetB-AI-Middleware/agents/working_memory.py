
import json

from copy import deepcopy
from datetime import datetime, timezone


class WorkingMemory:

    def __init__(
        self,
        max_entries=100,
        max_value_bytes=4096,
        max_total_bytes=65536
    ):

        limits = {
            "max_entries": max_entries,
            "max_value_bytes": max_value_bytes,
            "max_total_bytes": max_total_bytes
        }

        for name, value in limits.items():

            if type(value) is not int or value < 1:

                raise ValueError(
                    f"Invalid memory limit: {name}"
                )

        self.max_entries = max_entries
        self.max_value_bytes = max_value_bytes
        self.max_total_bytes = max_total_bytes

        self._entries = {}

    # ======================================
    # HELPER METHODS
    # ======================================

    @staticmethod
    def timestamp():

        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def validate_key(key):

        if not isinstance(key, str):

            raise ValueError(
                "Memory key must be a string!"
            )

        key = key.strip()

        if not key:

            raise ValueError(
                "Memory key must not be empty!"
            )

        if len(key) > 128:

            raise ValueError(
                "Memory key is too long!"
            )

        return key

    @staticmethod
    def serialize(value):

        try:

            return json.dumps(
                value,
                ensure_ascii=False,
                allow_nan=False,
                sort_keys=True,
                separators=(",", ":")
            )

        except (
            TypeError,
            ValueError,
            OverflowError,
            RecursionError
        ) as error:

            raise ValueError(
                "Memory value must be JSON serializable!"
            ) from error

    @classmethod
    def size_bytes(cls, value):

        return len(
            cls.serialize(value).encode("utf-8")
        )

    # ======================================
    # REMEMBER
    # ======================================

    def remember(self, key, value):

        key = self.validate_key(key)

        serialized = self.serialize(value)

        if len(serialized.encode("utf-8")) > self.max_value_bytes:

            raise ValueError(
                "Memory value exceeds size limit!"
            )

        exists = key in self._entries

        if not exists:

            if len(self._entries) >= self.max_entries:

                raise ValueError(
                    "Maximum memory entries reached!"
                )

        now = self.timestamp()

        created_at = (
            self._entries[key]["created_at"]
            if exists
            else now
        )

        entry = {
            "key": key,
            "value": json.loads(serialized),
            "created_at": created_at,
            "updated_at": now
        }

        # Validate changes before modifying memory.
        candidate = deepcopy(self._entries)

        candidate[key] = entry

        if self.size_bytes(candidate) > self.max_total_bytes:

            raise ValueError(
                "Total memory size limit exceeded!"
            )

        self._entries = candidate

        return {
            "success": True,
            "key": key,
            "updated": exists,
            "entry": deepcopy(entry)
        }

    # ======================================
    # RECALL
    # ======================================

    def recall(self, key):

        key = self.validate_key(key)

        if key not in self._entries:

            raise KeyError(
                f"Memory entry not found: {key}"
            )

        return deepcopy(
            self._entries[key]
        )

    # ======================================
    # FORGET
    # ======================================

    def forget(self, key):

        key = self.validate_key(key)

        if key not in self._entries:

            raise KeyError(
                f"Memory entry not found: {key}"
            )

        del self._entries[key]

        return {
            "success": True,
            "key": key,
            "deleted": True
        }

    # ======================================
    # LIST MEMORIES
    # ======================================

    def list_memories(self):

        return deepcopy(self._entries)

    # ======================================
    # CHECK EXISTENCE
    # ======================================

    def contains(self, key):

        key = self.validate_key(key)

        return key in self._entries

    # ======================================
    # CLEAR MEMORY
    # ======================================

    def clear(self):

        removed = len(self._entries)

        self._entries.clear()

        return {
            "success": True,
            "removed_entries": removed
        }

    # ======================================
    # MEMORY STATUS
    # ======================================

    def get_status(self):

        return {
            "entry_count": len(self._entries),
            "max_entries": self.max_entries,
            "used_bytes": self.size_bytes(
                self._entries
            ),
            "max_total_bytes": self.max_total_bytes,
            "max_value_bytes": self.max_value_bytes
        }

    # ======================================
    # EXPORT
    # ======================================

    def export(self):

        return {
            "schema_version": 1,
            "data_type": "WORKING_MEMORY",
            "exported_at": self.timestamp(),
            "status": self.get_status(),
            "entries": self.list_memories()
        }


# ==========================================
# MANUAL TEST
# ==========================================

if __name__ == "__main__":

    memory = WorkingMemory()

    print("\n========== WORKING MEMORY TEST ==========")

    print("\nRemember:")

    print(memory.remember(
        "test.object",
        {
            "name": "Example",
            "quantity": 6,
            "purpose": "Test information"
        }
    ))

    print("\nRecall:")

    print(memory.recall("test.object"))

    print("\nUpdate:")

    print(memory.remember(
        "test.object",
        {
            "name": "Example",
            "quantity": 8,
            "purpose": "Updated information"
        }
    ))

    print("\nMemory status:")

    print(memory.get_status())

    print("\nMemory export:")

    print(json.dumps(
        memory.export(),
        indent=4,
        ensure_ascii=False
    ))

    print("\nForget:")

    print(memory.forget("test.object"))

    print("\nFinal memory status:")

    print(memory.get_status())

    assert memory.get_status()["entry_count"] == 0

    print("\nWorking Memory test successful!")
