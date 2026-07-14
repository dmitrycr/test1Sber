import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from app.domain.enums import CheckStatus, DocumentType, IssueLevel, Program

ALLOWED_EXTENSIONS = frozenset({".pdf", ".docx", ".jpg", ".png"})
DEFAULT_MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024

REQUIRED_DOCUMENTS: dict[Program, tuple[DocumentType, ...]] = {
    Program.FEDERAL: (
        DocumentType.CONTRACT,
        DocumentType.SPECIFICATION,
        DocumentType.INVOICE,
        DocumentType.ACT,
    ),
    Program.REGIONAL: (
        DocumentType.CONTRACT,
        DocumentType.INVOICE,
        DocumentType.ACT,
    ),
}

DOCUMENT_LABELS: dict[DocumentType, str] = {
    DocumentType.CONTRACT: "договор",
    DocumentType.SPECIFICATION: "спецификация",
    DocumentType.INVOICE: "счёт",
    DocumentType.ACT: "акт/УПД",
}

_ACT_TOKENS = {
    "акт",
    "акта",
    "акту",
    "актом",
    "акте",
    "акты",
    "актов",
    "актам",
    "актами",
    "актах",
    "act",
    "упд",
    "upd",
}


@dataclass(frozen=True, slots=True)
class IssueData:
    level: IssueLevel
    message: str


@dataclass(frozen=True, slots=True)
class DocumentData:
    name: str
    extension: str
    content_type: str | None
    size_bytes: int
    detected_type: DocumentType | None
    is_valid: bool
    issues: tuple[IssueData, ...]


@dataclass(frozen=True, slots=True)
class PackageResult:
    status: CheckStatus
    reason: str
    issues: tuple[IssueData, ...]


def safe_filename(filename: str | None) -> str:
    if not filename:
        return ""
    return Path(filename.replace("\\", "/")).name.strip()


def _filename_tokens(filename: str) -> tuple[str, ...]:
    normalized = unicodedata.normalize("NFKC", Path(filename).stem).casefold()
    return tuple(re.findall(r"[0-9a-zа-яё]+", normalized))


def detect_document_type(filename: str) -> DocumentType | None:
    """Detect one document type from a normalized file name.

    Contract references in names such as ``specification_to_contract`` are ignored
    when exactly one more specific document marker is present. Names containing two
    non-contract types are treated as ambiguous and therefore unrecognized.
    """

    tokens = _filename_tokens(filename)
    matches: set[DocumentType] = set()

    for token in tokens:
        if token.startswith(("договор", "контракт")) or token == "contract":
            matches.add(DocumentType.CONTRACT)
        if token.startswith("специф") or token in {"spec", "specification"}:
            matches.add(DocumentType.SPECIFICATION)
        if token.startswith(("счет", "счёт")) or token == "invoice":
            matches.add(DocumentType.INVOICE)
        if token in _ACT_TOKENS:
            matches.add(DocumentType.ACT)

    specific_matches = matches - {DocumentType.CONTRACT}
    if len(specific_matches) == 1:
        return next(iter(specific_matches))
    if len(specific_matches) > 1:
        return None
    if DocumentType.CONTRACT in matches:
        return DocumentType.CONTRACT
    return None


def analyze_document(
    filename: str | None,
    size_bytes: int,
    content_type: str | None = None,
    *,
    max_file_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
) -> DocumentData:
    name = safe_filename(filename)
    extension = Path(name).suffix.casefold() if name else ""
    detected_type = detect_document_type(name) if name else None
    issues: list[IssueData] = []

    if not name:
        issues.append(IssueData(IssueLevel.ERROR, "Имя файла не указано"))
    if extension not in ALLOWED_EXTENSIONS:
        display_extension = extension or "без расширения"
        issues.append(
            IssueData(
                IssueLevel.ERROR,
                f"Недопустимый формат файла «{name or 'без имени'}»: {display_extension}",
            )
        )
    if size_bytes == 0:
        issues.append(IssueData(IssueLevel.ERROR, f"Файл «{name or 'без имени'}» пуст"))
    if size_bytes > max_file_size_bytes:
        limit_mb = max_file_size_bytes / (1024 * 1024)
        issues.append(
            IssueData(
                IssueLevel.ERROR,
                f"Размер файла «{name or 'без имени'}» превышает {limit_mb:g} МБ",
            )
        )
    if name and detected_type is None:
        issues.append(
            IssueData(
                IssueLevel.WARNING,
                f"Не удалось определить тип документа: «{name}»",
            )
        )

    is_valid = not any(issue.level is IssueLevel.ERROR for issue in issues)
    return DocumentData(
        name=name,
        extension=extension,
        content_type=content_type,
        size_bytes=size_bytes,
        detected_type=detected_type,
        is_valid=is_valid,
        issues=tuple(issues),
    )


def evaluate_package(program: Program, documents: list[DocumentData]) -> PackageResult:
    issues = [issue for document in documents for issue in document.issues]
    valid_types = {
        document.detected_type
        for document in documents
        if document.is_valid and document.detected_type is not None
    }

    for required_type in REQUIRED_DOCUMENTS[program]:
        if required_type not in valid_types:
            issues.append(
                IssueData(
                    IssueLevel.ERROR,
                    "Отсутствует обязательный документ: " + DOCUMENT_LABELS[required_type],
                )
            )

    errors = [issue for issue in issues if issue.level is IssueLevel.ERROR]
    if errors:
        return PackageResult(CheckStatus.REJECTED, errors[0].message, tuple(issues))
    if issues:
        return PackageResult(
            CheckStatus.APPROVED,
            "Пакет одобрен с предупреждениями",
            tuple(issues),
        )
    return PackageResult(CheckStatus.APPROVED, "Нарушений не выявлено", tuple())
