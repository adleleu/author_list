"""Generate the CHEOPS author list, affiliations, acknowledgements and email list.

Run `python author_list_notion.py` in the directory containing author_list_config.yaml.
Notion access also requires notion-server-details.yaml in that directory.
All six output files are written to the working directory.

Created by Adrien Leleu, with contributions from C. Broeg and L. Serrano.
"""

from __future__ import annotations

import re
import unicodedata
from importlib.metadata import version
from pathlib import Path
from typing import TypedDict

import pandas as pd
import yaml
from notion_client import Client
from notion_client.helpers import collect_paginated_api
from packaging.version import Version


# Keep in sync with the release tag for standalone copies.
__version__ = "3.1"

# Members of these groups are automatically included during their term.
AUTOMATIC_ROLES = {"CST", "Associate", "Board", "EO", "MA", "ESAPS", "SE"}

MISSION_ACKNOWLEDGEMENT = (
    "CHEOPS is an ESA mission in partnership with Switzerland with important "
    "contributions to the payload and the ground segment from Austria, Belgium, "
    "France, Germany, Hungary, Italy, Portugal, Spain, Sweden, and the United Kingdom. "
    "The CHEOPS Consortium would like to gratefully acknowledge the support received "
    "by all the agencies, offices, universities, and industries involved. Their "
    "flexibility and willingness to explore new approaches were essential to the "
    "success of this mission. CHEOPS data analysed in this article will be made "
    r"available in the CHEOPS mission archive (\url{https://cheops.unige.ch/archive_browser/})."
)


class AuthorGroups(TypedDict):
    """Reference names from the authors section of the configuration."""

    lead_author: str
    major_contributors_list: list[str]
    science_enablers_list: list[str]
    significant_contributors_list: list[str]
    selected_list: list[str]
    MA_nominees: list[str]


class OutputStyle(TypedDict):
    """Journal-specific settings from the flags section of the configuration."""

    flag_initials: bool
    flag_orcid: bool
    flag_inst_label: bool
    affil: str
    author_separator: str


# Input sources ---------------------------------------------------------------


def read_yaml(filename: str) -> dict:
    with open(filename, encoding="utf-8") as stream:
        return yaml.safe_load(stream)


def notion_plain_text(fragments: list[dict]) -> str:
    """Reassemble text split across links and formatting spans in Notion."""
    return "".join(fragment["plain_text"] for fragment in fragments)


def notion_record(page: dict) -> dict:
    """Convert one Notion page to the same author fields used by the CSV loader."""
    properties = page["properties"]

    def rich_text(field: str) -> str:
        return notion_plain_text(properties[field]["rich_text"])

    def date_start(field: str) -> str | None:
        date = properties[field]["date"]
        return date["start"] if date else None

    return {
        "Ref_Name": notion_plain_text(properties["Ref name"]["title"]),
        "First_Name": rich_text("First Name"),
        "Surname": rich_text("Surname"),
        "ID": [role["name"] for role in properties["ID"]["multi_select"]],
        "Joined": date_start("Joined"),
        "Departed": date_start("Departed"),
        "Address": rich_text("Address"),
        "Acknow": rich_text("Acknow"),
        "EMAIL": properties["EMAIL"]["email"],
        "ORCID": rich_text("ORCID") or None,
        "INSTITUT": rich_text("Institute"),
    }


def load_notion_authors() -> pd.DataFrame:
    """Fetch all named pages using the API supported by the installed client."""
    server = read_yaml("notion-server-details.yaml")["server"]
    print("Contacting Notion DB...")
    client = Client(auth=server["notion_token_cheops"])
    try:
        # notion-client 2.7 moved queries from databases to data sources.
        if Version(version("notion-client")) >= Version("2.7.0"):
            pages = collect_paginated_api(
                client.data_sources.query, data_source_id=server["stm_source_id"]
            )
        else:
            pages = collect_paginated_api(
                client.databases.query, database_id=server["cheops_db_id"]
            )
    finally:
        client.close()
    print("Data retrieved from Notion.")

    records = [
        notion_record(page) for page in pages if page["properties"]["Ref name"]["title"]
    ]
    data = pd.DataFrame.from_records(records)
    if not data.empty:
        for field in ("Joined", "Departed"):
            data[field] = pd.to_datetime(data[field])
    return data


def parse_roles(value: str) -> list[str]:
    """Accept semicolons from the template and commas from older exports."""
    return [role.strip() for role in re.split(r"[;,]", value) if role.strip()]


def load_csv_authors(filename: str) -> pd.DataFrame:
    data = pd.read_csv(filename, parse_dates=["Joined", "Departed"])
    data = data.rename(columns={"Ref name": "Ref_Name", "First Name": "First_Name"})
    data["ID"] = data["ID"].fillna("").map(parse_roles)
    return data.fillna({"Address": "", "Acknow": ""})


def load_authors(source: str, csv_filename: str) -> pd.DataFrame:
    """Use the reference name as the identity shared between both sources."""
    if source == "Notion":
        return load_notion_authors()
    if source == "CSV":
        return load_csv_authors(csv_filename)
    if source != "Notion and CSV":
        raise SystemExit("Set Source_of_author_data to 'Notion', 'CSV' or 'Notion and CSV'.")

    # A CSV override replaces the whole Notion row, including roles and dates.
    data = pd.concat(
        [load_notion_authors(), load_csv_authors(csv_filename)], ignore_index=True
    )
    duplicates = data.duplicated("Ref_Name", keep="last")
    if duplicates.any():
        print(f"Warning: {duplicates.sum()} duplicate author records. CSV takes precedence.")
    return data.loc[~duplicates].copy()


# Diagnostics -----------------------------------------------------------------


ALLOWED_CHARACTER = re.compile(
    r"[\x20-\x7E\xA1-\xFF’”\u201C\u201E\u2018\u2016\u2017"
    r"ĄąĆćĘęŁłŃńŚśŹźŻż"  # Polish letters outside Latin-1
    r"ČčĎďĚěŇňŘřŠšŤťŮůŽž]"  # Czech letters outside Latin-1
)
CONTROL_NAMES = {"\t": "CHARACTER TABULATION", "\n": "LINE FEED", "\r": "CARRIAGE RETURN"}


def character_warning(author: str, field: str, text: str, offset: int) -> str:
    """Mark the character in context and report its one-based position in the field."""
    char = text[offset]
    if char.isprintable():
        issue = "Printable character outside the allowed range"
    else:
        issue = "Non-printable character"

    code_point = f"U+{ord(char):04X}"
    name = unicodedata.name(char, CONTROL_NAMES.get(char, "UNNAMED CHARACTER"))
    line = text.count("\n", 0, offset) + 1
    column = offset - text.rfind("\n", 0, offset)
    start = max(0, offset - 20)
    end = offset + 21
    before = ("…" if start else "") + text[start:offset]
    after = text[offset + 1:end] + ("…" if end < len(text) else "")
    context = f"{before}[{code_point}]{after}"
    return (
        f"Warning: {issue} {code_point} {name} in {author!r}, "
        f"field {field!r}, line {line}, column {column}.\n"
        f"  {context!r}"
    )


def warn_about_unusual_characters(author_data: pd.DataFrame) -> None:
    """Check all text fields, including those of authors outside the paper."""
    for row in author_data.to_dict("records"):
        for field, value in row.items():
            if not isinstance(value, str):
                continue
            for offset, char in enumerate(value):
                if not char.isprintable() or not ALLOWED_CHARACTER.fullmatch(char):
                    print(character_warning(row["Ref_Name"], field, value, offset))


def validate_author_data(data: pd.DataFrame) -> pd.DataFrame:
    """Report input issues and normalize missing name fields before sorting."""
    if data.empty:
        raise SystemExit("No author records found in the configured sources.")

    warn_about_unusual_characters(data)
    for field in ("First_Name", "Surname"):
        for name in data.loc[data[field].isna(), "Ref_Name"]:
            print(f"Warning: Missing {field} for {name}. Using an empty string.")
    return data.fillna({"First_Name": "", "Surname": ""})


# Author selection and ordering ------------------------------------------------


def priority_authors(groups: AuthorGroups) -> list[str]:
    """Keep the lead and contributor groups in the order specified in YAML."""
    ordered = [groups["lead_author"]]
    for group in (
        groups["major_contributors_list"],
        groups["science_enablers_list"],
        groups["significant_contributors_list"],
    ):
        overlap = set(ordered).intersection(group)
        if overlap:
            names = ", ".join(sorted(overlap))
            raise SystemExit(f"Authors listed in multiple priority groups: {names}")
        ordered.extend(group)
    return ordered


def surname_sort_key(surname: str) -> bytes:
    """Ignore preceding initials and diacritics for the alphabetical section."""
    family_name = surname.rsplit(".", 1)[-1]
    return unicodedata.normalize("NFKD", family_name).encode("ascii", "ignore")


def select_authors(
    data: pd.DataFrame, groups: AuthorGroups, paper_date: pd.Timestamp
) -> pd.DataFrame:
    """Place priority authors first, then sort all other eligible authors by surname."""
    priority = priority_authors(groups)
    requested = priority + groups["selected_list"] + groups["MA_nominees"]
    available = set(data["Ref_Name"])
    for name in requested:
        if name not in available:
            raise SystemExit(f'Missing author "{name}" in the database.')

    enablers = data.loc[data["ID"].map(lambda roles: "SE" in roles), "Ref_Name"]
    if not set(groups["science_enablers_list"]).issubset(enablers):
        print("Warning: A selected science enabler is missing from the official list.")

    # Dates apply only to automatic inclusion. Both term boundaries are exclusive.
    manual = data[data["Ref_Name"].isin(requested)]
    members = data[data["ID"].map(lambda roles: not AUTOMATIC_ROLES.isdisjoint(roles))]
    active = members[
        (members["Joined"] < paper_date) & (paper_date < members["Departed"])
    ]

    # Preserve database order for tied surnames, with manual selections first.
    selected = pd.concat([manual, active]).drop_duplicates("Ref_Name")
    selected = selected.set_index("Ref_Name", drop=False)
    remaining = selected.drop(index=priority)
    sort_keys = remaining["Surname"].map(surname_sort_key)
    order = priority + sort_keys.sort_values(kind="stable").index.tolist()
    return selected.loc[order].reset_index(drop=True)


# Names and affiliations ------------------------------------------------------


def get_initials(fullname: str) -> str:
    """Preserve abbreviations, hyphens and common Hungarian digraphs."""
    digraphs = {"sz", "gy", "cs", "dz", "zs"}
    initials = []
    for name in fullname.split():
        if "-" not in name and "." in name:
            initials.append(name)
            continue

        parts = []
        for part in name.split("-"):
            if not part:
                continue
            initial = part[0].upper()
            if part[:2].lower() in digraphs:
                initial += part[1]
            parts.append(initial + ".")
        if parts:
            initials.append("-".join(parts))
    return "~".join(initials)


def split_entries(text: str) -> list[str]:
    """Addresses and acknowledgements can both contain semicolon-separated entries."""
    return [entry.strip() for entry in text.split(";") if entry.strip()]


def format_affiliations(
    address: str, institutes: dict[str, int], style: OutputStyle
) -> str:
    """Assign one-based institute numbers in order of first appearance."""
    markers = []
    for institute in split_entries(address):
        number = institutes.setdefault(institute, len(institutes) + 1)
        marker = rf"\ref{{inst:{number}}}" if style["flag_inst_label"] else str(number)
        markers.append(marker)

    # A missing affiliation has historically been marked with a zero.
    numbers = ",".join(markers) or "0"
    command = style["affil"]
    closing = "$" if command.startswith("$") else ""
    return f"{command}{{{numbers}}}{closing}"


def format_institutes(institutes: dict[str, int], use_labels: bool) -> str:
    lines = []
    for address, number in institutes.items():
        marker = rf"\label{{inst:{number}}}" if use_labels else f"$^{{{number}}}$"
        lines.append(f"{marker} {address}")
    return " \\and\n".join(lines) + "\n" if lines else ""


def orcid_link(identifier: str) -> str:
    return (
        r"\,$^{\href{https://orcid.org/" + identifier
        + r"}{\protect\includegraphics[height=0.19cm]{figures/orcid.pdf}}}$"
    )


def format_author_lists(authors: pd.DataFrame, style: OutputStyle) -> dict[str, str]:
    """Build the two author lists and their shared institute numbering together."""
    institutes = {}
    latex_lines = []
    plain_lines = []
    separator = style["author_separator"]

    for position, author in enumerate(authors.itertuples(index=False), start=1):
        first = author.First_Name
        if not first.strip():
            print(f"Warning: Author {author.Ref_Name} has no first name.")
        if style["flag_initials"]:
            first = get_initials(first)
        else:
            first = re.sub(r"\s+", "~", first)
        surname = re.sub(r"\s+", "~", author.Surname.strip())
        plain_lines.append(f"{first} {surname},\n")

        affiliations = format_affiliations(author.Address, institutes, style)
        line = f"{first}~{surname}{affiliations}"
        if style["flag_orcid"] and pd.notna(author.ORCID) and author.ORCID != "missing":
            line += orcid_link(str(author.ORCID))

        if position < len(authors):
            line += separator
        if position == len(authors) - 1 and not separator.startswith(r"\and"):
            line += "and"
        latex_lines.append(line + "\n")

    return {
        "authors.txt": "".join(latex_lines),
        "authors_lin.txt": "".join(plain_lines),
        "institutes.txt": format_institutes(institutes, style["flag_inst_label"]),
    }


# Acknowledgements ------------------------------------------------------------


def collect_acknowledgements(authors: pd.DataFrame) -> dict[str, list[str]]:
    """Keep each statement once, in author order, with its contributing authors."""
    statements = {}
    for author in authors.itertuples(index=False):
        for statement in split_entries(author.Acknow):
            if statement == MISSION_ACKNOWLEDGEMENT:
                continue
            contributors = statements.setdefault(statement, [])
            if author.Ref_Name not in contributors:
                contributors.append(author.Ref_Name)
    return statements


def end_sentence(text: str) -> str:
    return text if text.endswith(".") else text + "."


# Only a single set of initials directly before the verb is safe to combine.
# Shared credits such as "MF and CMP gratefully acknowledge ..." must stay intact.
SINGLE_CREDIT = re.compile(
    r"(?P<initials>(?:[A-Z]\.\s*)+[A-Z]?|[A-Z]{2,}[a-z]?)"
    r"\s+acknowledges?\s+(?P<funding>.+)"
)


def magic_merge_acknowledgements(
    author_ack: dict[str, list[str]],
) -> dict[str, list[str]]:
    """Combine matching credits using the initials supplied in the original text."""
    by_funding = {}
    for statement in author_ack:
        match = SINGLE_CREDIT.fullmatch(statement)
        if match:
            funding = end_sentence(match["funding"])
            initials = match["initials"].strip()
            by_funding.setdefault(funding, []).append((statement, initials))

    merged = {}
    remaining = author_ack.copy()
    for funding, credits in by_funding.items():
        initials = list(dict.fromkeys(label for _, label in credits))
        if len(initials) < 2:
            continue

        if len(initials) == 2:
            attribution = " and ".join(initials)
        else:
            attribution = ", ".join(initials[:-1]) + ", and " + initials[-1]

        # Remove originals only after a group qualifies for merging. Unmatched
        # statements follow the merged groups in their original order.
        contributors = []
        for statement, _ in credits:
            contributors.extend(remaining.pop(statement))
        merged[f"{attribution} acknowledge {funding}"] = list(dict.fromkeys(contributors))

    return {**merged, **remaining}


def format_acknowledgements(statements: dict[str, list[str]]) -> str:
    """Start both versions with the mission statement and put one credit per line."""
    return "".join(
        end_sentence(statement) + " \n"
        for statement in (MISSION_ACKNOWLEDGEMENT, *statements)
    )


def build_outputs(authors: pd.DataFrame, style: OutputStyle) -> dict[str, str]:
    """Prepare all six documents before opening any output files."""
    outputs = format_author_lists(authors, style)
    statements = collect_acknowledgements(authors)
    merged = magic_merge_acknowledgements(statements)
    outputs["acknowledgements_magic_merge.txt"] = format_acknowledgements(merged)
    outputs["acknowledgements.txt"] = format_acknowledgements(statements)
    outputs["emails.txt"] = "".join(
        email.rstrip() + ", " for email in authors["EMAIL"] if isinstance(email, str)
    )
    return outputs


def main() -> None:
    print(f"CHEOPS author list v{__version__}")
    config = read_yaml("author_list_config.yaml")
    files = config["filenames"]
    source = files["Source_of_author_data"]
    paper_date = pd.Timestamp(config["paper_date"])
    print(f"Using author data from {source}.")

    data = load_authors(source, files["filename_CSV"])
    data = validate_author_data(data)
    authors = select_authors(data, config["authors"], paper_date)
    outputs = build_outputs(authors, config["flags"])

    for filename, contents in outputs.items():
        Path(filename).write_text(contents, encoding="utf-8")
        print(f"File {filename} written.")
    print("Done.")


if __name__ == "__main__":
    main()
