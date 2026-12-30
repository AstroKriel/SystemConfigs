## { MODULE

##
## === DEPENDENCIES
##

## stdlib
import dataclasses
import json

from dataclasses import dataclass
from pathlib import Path

##
## === DATA TYPES
##


@dataclass(frozen=True)
class RecordedLink:
    """
    One link or copy that this repo made on this machine; every path is a full path.

    `backup_path` is where the file that was at the target before is kept, if there was one.
    """

    config_name: str
    source_path: str
    target_path: str
    is_copy: bool = False
    requires_sudo: bool = False
    backup_path: str | None = None


@dataclass(frozen=True)
class LinkRecord:
    """Every link this repo has made on this machine, at most one per target."""

    links: tuple[RecordedLink, ...] = ()

    def find_link(
        self,
        *,
        target_path: str,
    ) -> RecordedLink | None:
        for link in self.links:
            if link.target_path == target_path:
                return link
        return None

    def get_config_links(
        self,
        *,
        config_name: str,
    ) -> tuple[RecordedLink, ...]:
        return tuple(_link for _link in self.links if _link.config_name == config_name)

    def add_link(
        self,
        *,
        link: RecordedLink,
    ) -> "LinkRecord":
        """Return a record with `link` in place of any other link at the same target."""
        other_links = self.remove_link(target_path=link.target_path).links
        return LinkRecord(links=(*other_links, link))

    def remove_link(
        self,
        *,
        target_path: str,
    ) -> "LinkRecord":
        return LinkRecord(links=tuple(_link for _link in self.links if _link.target_path != target_path))


##
## === LOAD AND SAVE
##


def load_link_record(
    *,
    record_path: Path,
) -> LinkRecord:
    """Return the saved record; an empty one when nothing was recorded on this machine yet."""
    record_exists = record_path.exists()
    if not record_exists:
        return LinkRecord()
    try:
        raw_links = json.loads(record_path.read_text())["links"]
        return LinkRecord(links=tuple(RecordedLink(**_raw_link) for _raw_link in raw_links))
    except (ValueError, KeyError, TypeError) as error:
        raise ValueError(f"link record can't be read: {record_path}.") from error


def save_link_record(
    *,
    link_record: LinkRecord,
    record_path: Path,
) -> None:
    """Write the record to a new file, then swap it in, so an interrupted run never leaves half a record."""
    record_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    sorted_links = sorted(
        link_record.links,
        key=lambda _link: _link.target_path,
    )
    raw_record = {"links": [dataclasses.asdict(_link) for _link in sorted_links]}
    new_record_path = record_path.with_name(f"{record_path.name}.new")
    new_record_path.write_text(json.dumps(raw_record, indent=2) + "\n")
    new_record_path.replace(record_path)


## } MODULE
