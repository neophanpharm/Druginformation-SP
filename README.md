# Workspace Tra cứu & Tìm kiếm Thông tin Thuốc

Workspace chuyên dụng để **tìm kiếm, tra cứu và đối chiếu tài liệu tham khảo thông tin thuốc** cùng AI Agent, kết hợp:
- **Kho nội bộ (chỉ đọc):** `D:/OPENCODE-VIBING/DƯỢC` (hơn 670 tài liệu gốc, 615 PDF + hệ thống MOC/Knowledge Base Obsidian) và thư mục bổ sung tại chỗ `Input/`.
- **Nguồn trực tuyến:** PubMed, Europe PMC, OpenAlex, openFDA, ClinicalTrials.gov, PubChem, ChEMBL, bioRxiv/medRxiv.

Mọi câu trả lời đều đi kèm **trích dẫn chuẩn**, **câu gốc nguyên văn (verbatim quote)**, **số trang/mục chính xác** và **liên kết mở trực tiếp** để truy xuất ngược.

---

## Cấu trúc thư mục

```text
Thông tin thuốc/
├── AGENTS.md                         # Quy ước scope & chuẩn truy xuất ngược cho AI Agent
├── README.md                         # Tài liệu này
├── requirements.txt                  # Phụ thuộc Python (pymupdf)
├── .agents/
│   └── skills/
│       └── drug-info-search/
│           └── SKILL.md              # Quy trình tra cứu nội bộ + online từng bước
├── scripts/
│   └── pdf_quote.py                  # Công cụ tìm kiếm & trích nguyên văn theo trang PDF/DOCX/MD
├── Input/                            # Tài liệu bổ sung tại chỗ (tùy chọn)
└── searches/                         # Lưu báo cáo tra cứu sâu khi có yêu cầu
```

---

## Cài đặt nhanh (Python)

```powershell
py -3 -m pip install -r requirements.txt
```

## Ví dụ dùng `scripts/pdf_quote.py`

```powershell
# 1. Tìm nhanh tên file trong kho nội bộ DƯỢC
py -3 scripts/pdf_quote.py find-files "D:/OPENCODE-VIBING/DƯỢC" -q "vancomycin"

# 2. Tìm từ khóa kèm số trang & đoạn trích gốc trong 1 PDF hoặc 1 thư mục
py -3 scripts/pdf_quote.py search "Input/IDSA 2026.pdf" -q "aztreonam" -q "avibactam"

# 3. Đọc nguyên văn các trang cụ thể của 1 file PDF
py -3 scripts/pdf_quote.py pages "Input/IDSA 2026.pdf" --pages 12-13
```
