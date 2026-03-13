from dataclasses import dataclass
from datetime import datetime


@dataclass
class Lead:
    source: str
    title: str
    url: str
    excerpt: str
    published_at: datetime | None
    raw_text: str
    priority: int = 0
    reason: str = ""
