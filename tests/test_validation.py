import pytest

from app.domain.enums import CheckStatus, DocumentType, IssueLevel, Program
from app.domain.validation import (
    DEFAULT_MAX_FILE_SIZE_BYTES,
    analyze_document,
    detect_document_type,
    evaluate_package,
    safe_filename,
)


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("договор_47.pdf", DocumentType.CONTRACT),
        ("КОНТРАКТ.PDF", DocumentType.CONTRACT),
        ("contract-final.docx", DocumentType.CONTRACT),
        ("спецификация_к_договору.pdf", DocumentType.SPECIFICATION),
        ("счёт-фактура.jpg", DocumentType.INVOICE),
        ("СЧЕТ_123.PNG", DocumentType.INVOICE),
        ("акт_выполненных_работ.pdf", DocumentType.ACT),
        ("УПД-55.pdf", DocumentType.ACT),
        ("scan_0041.jpg", None),
        ("акт_и_счет.pdf", None),
    ],
)
def test_detect_document_type(filename: str, expected: DocumentType | None) -> None:
    assert detect_document_type(filename) is expected


def test_contract_is_not_misclassified_as_act() -> None:
    assert detect_document_type("контракт.pdf") is DocumentType.CONTRACT


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("../../договор.pdf", "договор.pdf"),
        (r"C:\uploads\счет.pdf", "счет.pdf"),
        (None, ""),
    ],
)
def test_safe_filename(raw: str | None, expected: str) -> None:
    assert safe_filename(raw) == expected


@pytest.mark.parametrize("extension", ["pdf", "docx", "jpg", "png", "PDF"])
def test_allowed_extensions(extension: str) -> None:
    document = analyze_document(f"договор.{extension}", 100)
    assert document.is_valid
    assert not [issue for issue in document.issues if issue.level is IssueLevel.ERROR]


def test_jpeg_is_not_allowed() -> None:
    document = analyze_document("договор.jpeg", 100)
    assert not document.is_valid
    assert any("Недопустимый формат" in issue.message for issue in document.issues)


def test_size_limit_boundary() -> None:
    at_limit = analyze_document("договор.pdf", DEFAULT_MAX_FILE_SIZE_BYTES)
    over_limit = analyze_document("договор.pdf", DEFAULT_MAX_FILE_SIZE_BYTES + 1)
    assert at_limit.is_valid
    assert not over_limit.is_valid
    assert any("превышает 20 МБ" in issue.message for issue in over_limit.issues)


def test_empty_file_is_invalid() -> None:
    document = analyze_document("договор.pdf", 0)
    assert not document.is_valid
    assert any("пуст" in issue.message for issue in document.issues)


def test_unknown_name_is_warning_only() -> None:
    document = analyze_document("scan_0041.jpg", 100)
    assert document.is_valid
    assert document.detected_type is None
    assert document.issues[0].level is IssueLevel.WARNING


def _document(filename: str, size: int = 100):
    return analyze_document(filename, size)


def test_complete_federal_package_is_approved() -> None:
    result = evaluate_package(
        Program.FEDERAL,
        [
            _document("договор.pdf"),
            _document("спецификация.pdf"),
            _document("счет.pdf"),
            _document("акт.pdf"),
        ],
    )
    assert result.status is CheckStatus.APPROVED
    assert result.reason == "Нарушений не выявлено"
    assert result.issues == ()


def test_federal_without_specification_is_rejected() -> None:
    result = evaluate_package(
        Program.FEDERAL,
        [_document("договор.pdf"), _document("счет.pdf"), _document("акт.pdf")],
    )
    assert result.status is CheckStatus.REJECTED
    assert result.reason == "Отсутствует обязательный документ: спецификация"


def test_regional_does_not_require_specification() -> None:
    result = evaluate_package(
        Program.REGIONAL,
        [_document("договор.pdf"), _document("счет.pdf"), _document("акт.pdf")],
    )
    assert result.status is CheckStatus.APPROVED


def test_warning_does_not_reject_complete_package() -> None:
    result = evaluate_package(
        Program.REGIONAL,
        [
            _document("договор.pdf"),
            _document("счет.pdf"),
            _document("акт.pdf"),
            _document("scan.jpg"),
        ],
    )
    assert result.status is CheckStatus.APPROVED
    assert result.reason == "Пакет одобрен с предупреждениями"


def test_invalid_required_file_does_not_satisfy_completeness() -> None:
    result = evaluate_package(
        Program.REGIONAL,
        [_document("договор.exe"), _document("счет.pdf"), _document("акт.pdf")],
    )
    assert result.status is CheckStatus.REJECTED
    assert any(
        issue.message == "Отсутствует обязательный документ: договор" for issue in result.issues
    )


def test_duplicate_document_type_is_allowed() -> None:
    result = evaluate_package(
        Program.REGIONAL,
        [
            _document("договор_1.pdf"),
            _document("договор_2.pdf"),
            _document("счет.pdf"),
            _document("акт.pdf"),
        ],
    )
    assert result.status is CheckStatus.APPROVED
