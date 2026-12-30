"""Column mixins shared by models. A model inherits `Base` (db/base.py) plus these mixins."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column


class UUIDPrimaryKeyMixin:
    # UUIDs rather than sequential integers: IDs appear in URLs, and counting integers let
    # anyone estimate how many records exist or guess other records' IDs.
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)


class TimestampMixin:
    # eager_defaults: fetch server-generated values (via RETURNING) during the flush. Otherwise
    # reading e.g. `updated_at` after an update triggers a lazy load, which fails in async code
    # with MissingGreenlet.
    __mapper_args__ = {"eager_defaults": True}

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
