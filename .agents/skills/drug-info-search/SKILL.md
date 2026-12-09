---
name: drug-info-search
description: Quy trình tra cứu và đối chiếu thông tin thuốc từ kho nội bộ (D:/OPENCODE-VIBING/DƯỢC, Input/) và cơ sở dữ liệu y sinh trực tuyến (PubMed, Europe PMC, OpenAlex, openFDA, ClinicalTrials.gov), có trích dẫn chuẩn và trích xuất nguyên văn câu gốc kèm số trang để truy xuất ngược.
---

# Quy trình tra cứu thông tin thuốc có truy xuất ngược

## Bước 1: Làm rõ câu hỏi lâm sàng
- Xác định nhanh các yếu tố cốt lõi (PICO nếu phù hợp): **Hoạt chất / Nhóm thuốc**, **Đối tượng bệnh nhân** (tuổi, chức năng thận/gan, thai kỳ, bệnh nền), **Câu hỏi cụ thể** (liều, chỉnh liều, tương tác, ADR, chỉ định, phác đồ thay thế, độ ổn định/cách pha).
- Xác định phạm vi nguồn cần tra:
  - Chỉ nội bộ (`D:/OPENCODE-VIBING/DƯỢC` + `Input/`)
  - Chỉ online
  - Cả nội bộ và online (mặc định khi câu hỏi cần đối chiếu hướng dẫn nội bộ với bằng chứng cập nhật).

## Bước 2: Tra cứu kho nội bộ (Read-only)
Tuyệt đối **không chỉnh sửa hay ghi file** vào `D:/OPENCODE-VIBING/DƯỢC`.

1. **Định vị nhanh chủ đề & tên file:**
   - Chạy `py -3 scripts/pdf_quote.py find-files "D:/OPENCODE-VIBING/DƯỢC" -q "<hoạt chất/bệnh>"`
   - Hoặc kiểm tra nhanh `00_Meta/02_MOCs/MASTER_INDEX.md`, các file `00_Meta/03_Library_Index/Lib_*.md`, và note tương ứng trong `02_Knowledge_Base/`.
   - Kiểm tra thêm thư mục `Input/` của workspace hiện tại nếu có tài liệu liên quan.
2. **Xác định file gốc:**
   - Lấy đường dẫn từ trường `original_file` trong note hoặc từ bảng mục lục `Lib_*.md` (thường nằm trong `D:/OPENCODE-VIBING/DƯỢC/01_Inbox/Classified_Files/Clinical_Practice_Archive/`).
3. **Trích câu gốc + số trang từ file gốc:**
   - Tìm vị trí từ khóa trong PDF/DOCX:
     `py -3 scripts/pdf_quote.py search "<đường_dẫn_file>" -q "<từ_khóa_1>" -q "<từ_khóa_2>"`
   - Đọc đầy đủ trang chứa bằng chứng để đảm bảo lấy đúng câu nguyên văn, không cắt cụt ngữ cảnh (đặc biệt là điều kiện loại trừ, ngưỡng CrCl/eGFR, chú thích bảng):
     `py -3 scripts/pdf_quote.py pages "<đường_dẫn_file.pdf>" --pages <trang>`
   - Nếu trang PDF là ảnh scan không có lớp text, ghi chú rõ cần xem trực tiếp trang ảnh hoặc đọc bằng công cụ đọc file PDF (`read_file`).

## Bước 3: Tra cứu trực tuyến (Online)
Đọc `SKILL.md` của các skill phù hợp trước khi gọi công cụ:
- **Nhãn thuốc / Cảnh báo an toàn / FAERS:** `openfda-database`
- **Tài liệu y khoa / Guideline / RCT / Phân tích gộp:** `pubmed-database`, `literature-search-europepmc`, `literature-search-openalex`
- **Thử nghiệm lâm sàng:** `clinical-trials-database`
- **Hóa dược / Cơ chế / Bioactivity:** `pubchem-database`, `chembl-database`
- **Tải toàn văn & bóc tách vị trí trích dẫn:** `paper-finder` + `paper-processing` (lưu tạm vào `searches/<slug>/papers/` nếu người dùng yêu cầu lưu hồ sơ hoặc cần đọc PDF nhiều trang).
- **Kiểm chứng chéo thư mục & câu gốc (khi tra cứu sâu):** `citation-checker`.

Quy tắc khi lấy câu gốc từ bài online:
- Ưu tiên lấy toàn văn từ Europe PMC / PMC Open Access / PDF tải về để trích được **câu gốc + mục + số trang**.
- Nếu bài đóng phí chỉ có tóm tắt (abstract), chỉ trích nguyên văn câu trong abstract và ghi rõ **`[Chỉ có tóm tắt – Abstract]`**.
- Nếu buộc phải dùng preprint (`literature-search-biorxiv`), kiểm tra xem đã có bản xuất bản chính thức chưa và gắn nhãn **`[Bản tiền ấn phẩm – chưa qua bình duyệt]`**.

## Bước 4: Đối chiếu & Tổng hợp
- Đối chiếu nhất quán giữa nội bộ và online (lưu ý năm cập nhật: ví dụ IDSA 2026 vs IDSA 2023, ESC 2026 vs ESC 2021, phác đồ BV Xanh Pôn 2025). Nếu có điểm khác biệt, trình bày rõ cả hai để bác sĩ/dược sĩ cân nhắc bối cảnh lâm sàng.
- Kiểm tra lại 100% con số, đơn vị (`mg`, `mcg`, `mL/phút`, `%`, `q8h`), số trang PDF và chuỗi nguyên văn trước khi xuất câu trả lời.

## Bước 5: Định dạng trả lời chuẩn truy xuất ngược

Trình bày trực tiếp trên chat theo mẫu:

```markdown
## 1. Trả lời tóm tắt
(Trả lời thẳng câu hỏi lâm sàng, súc tích, gắn trích dẫn [1], [2]…)

## 2. Bằng chứng & Câu gốc truy xuất ngược

### [1] <Tên tài liệu / Tác giả (Năm)>
- **Nguồn:** Nội bộ ([Tên file.pdf](file:///D:/...)) *(hoặc Online: PMID ..., DOI ...)*
- **Vị trí:** Trang PDF X (Mục Y / Bảng Z) *(hoặc `[Chỉ có tóm tắt – Abstract]`)*
- **Câu gốc nguyên văn:**
  > "..."
- **Diễn giải áp dụng:** (1–2 câu ngắn gọn liên hệ trực tiếp với câu hỏi)

## 3. Tài liệu tham khảo
**Nguồn nội bộ**
1. ...

**Nguồn trực tuyến**
2. ...
```

Chỉ lưu ra `searches/<ten-chu-de>/report.md` khi tra cứu sâu nhiều nguồn hoặc khi người dùng yêu cầu lưu hồ sơ.
