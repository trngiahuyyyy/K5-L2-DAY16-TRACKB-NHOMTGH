# Day 16 · Đề B · Tìm tình huống hiếm từ mô tả

Biến mô tả tình huống thành tiêu chí để kiểm từng kết quả tìm kiếm. So sánh hai cách tìm trên cùng kho. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề B. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Viết tình huống trong `protocol.scenario` và cách xác nhận một kết quả đúng trong `protocol.verification_rule`. Chọn `image` hoặc `clip` cho `evaluation_unit`. Dùng clip nếu tiêu chí đòi bằng chứng theo thời gian.
- Điền `evidence/selected.csv` với `method=baseline` cho cách tìm đơn giản và `method=proposed` cho cách của nhóm. Dùng cùng kho và cùng `K` (số kết quả cần kiểm mỗi cách). Đánh `rank` từ 1 đến `K` cho mỗi cách.
- Kiểm thủ công từng kết quả. Điền `verified=true` nếu đúng tình huống và `false` nếu đã kiểm và kết quả sai. Một mẫu xuất hiện ở cả hai danh sách dùng cùng kết quả xác minh.
- Tính **precision@K = số kết quả đúng trong K kết quả đầu ÷ K**. Ghi tử số, mẫu số, số nhóm cảnh và một ví dụ sai. Nếu chưa xác minh đủ K, nộp các dòng đã kiểm và ghi rõ phần còn thiếu.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "B",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "clip",
    "baseline": {
      "name": "Lọc theo metadata",
      "seed": null
    },
    "proposed": {
      "name": "Tìm theo mô tả",
      "seed": null
    },
    "split_rule": "Chốt kho clip trước khi tìm.",
    "verification_rule": "Xem từng clip và xác minh người đi bộ di chuyển từ bên này sang bên kia đường.",
    "k": 2,
    "scenario": "Một người đi bộ băng qua đường."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
clip-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference
baseline,1,clip-02,false,README.md
baseline,2,clip-03,true,README.md
proposed,1,clip-01,true,README.md
proposed,2,clip-03,true,README.md
```

Kết quả ví dụ: precision@2 của đối chứng là **1/2 (50%)** và của cách nhóm đề xuất là **2/2 (100%)**.

## Khung báo cáo nộp bài

### Vấn đề và nghiên cứu

- **Phạm vi và tình huống mục tiêu (`scenario`)**: Tìm các ảnh thực tế chứa tình huống hiếm **“Người đi xe máy chở từ 2 người trở lên trên cùng một chiếc xe trên đường phố”** từ kho 5.000 ảnh cố định (`coco-val2017-v1`, đơn vị đánh giá `evaluation_unit = image`). Tình huống này quan sát được trực tiếp trên ảnh tĩnh (không yêu cầu bằng chứng chuyển động theo thời gian) và rất quan trọng trong bài toán phát hiện người tham gia giao thông dễ bị tổn thương (VRU — *Vulnerable Road Users*) tại đô thị châu Á, nơi 2–3 người ngồi chồng lấn trên cùng một xe máy thường gây bỏ sót hoặc gộp nhầm khung bao.
- **Tiêu chí xác minh (`verification_rule`)**: Một ảnh được đánh dấu `verified = true` khi và chỉ khi thỏa đồng thời 3 điều kiện khi kiểm bằng mắt:
  1. Khung cảnh là **ảnh chụp ngoài trời/đường phố thực tế** (loại tranh vẽ, áp phích tủ kính, triển lãm trong nhà, sân rừng).
  2. Có ít nhất **1 xe máy/scooter 2 bánh** (loại xe đạp và xe địa hình 4 bánh ATV).
  3. Thấy rõ **≥ 2 người đang cùng ngồi trên cùng 1 chiếc xe máy đó** (loại trường hợp người đứng cạnh xe đỗ, 2 xe riêng biệt đi gần nhau, hoặc bị che khuất thân xe không xác minh được).
- **Giả thuyết và nghiên cứu tham khảo**:
  - Lọc bằng metadata đối tượng đơn thuần (`motorcycle` + `≥ 2 person`) dễ bị nhiễu nặng do **mất thông tin quan hệ không gian** (không phân biệt được người đang ngồi chung xe với người đi bộ xung quanh xe đỗ/trưng bày).
  - Tuy nhiên, truy hồi trực tiếp bằng mô hình ngôn ngữ–thị giác toàn ảnh như CLIP (*Radford et al., ICML 2021 — "Learning Transferable Visual Models From Natural Language Supervision"*) cũng gặp hai hạn chế đã được chỉ ra trong tài liệu kỹ thuật: (a) khó đếm chính xác số người và dễ nhầm quan hệ vị trí (*bag-of-concepts*), (b) ở độ phân giải đầu vào `224×224`, xe máy trong ảnh đường phố rộng trở nên quá nhỏ để nhận diện số người ngồi trên yên.
  - Từ đó, nhóm đề xuất kiến trúc **2 tầng Coarse-to-Fine không dùng nhãn gốc (`zero-leakage`)**:
    - **Tầng 1 (High-Recall Screening)**: Dùng **CLIP ViT-B/32** truy hồi rộng top `M = 500` ảnh từ toàn kho 5.000 ảnh theo nhóm câu mô tả xe máy/scooter có người đi trên đường (không dùng prompt âm loại ô tô/xe buýt/xe đạp ở tầng 1 để tránh đánh rơi các cảnh giao thông hỗn hợp thực tế).
    - **Tầng 2 (Detector-Guided Co-Riding Geometry + Local Crop Reranking)**: Chạy bộ phát hiện **YOLO11n** (*Jocher et al., Ultralytics 2024*) trên 500 ảnh ứng viên để phát hiện các khung `motorcycle` và `person`, gán duy nhất mỗi người vào tối đa 1 xe máy phù hợp nhất theo ràng buộc vị trí ngồi trên yên và tỉ lệ kích thước, kiểm tra điều kiện cặp đồng cưỡi ngồi sát nhau trên cùng 1 xe, sau đó **phóng cận cảnh (crop)** cụm xe + người lái để chấm xác suất softmax đối chứng bằng CLIP (so sánh mô tả chở đôi với các ca nhiễu: đi 1 mình, xe đỗ, xe đạp, tranh vẽ, ATV) kết hợp xác suất bối cảnh đường phố thực tế.

### Dữ liệu và quyền sử dụng

- **Nguồn dữ liệu**: Bộ ảnh kiểm định **COCO 2017 Val (`val2017`)** gồm **5.000 ảnh** tải từ nguồn chính thức (`https://cocodataset.org/#download`, phiên bản `2017-val`, truy cập ngày `2026-11-30`). Lý do chọn: kích thước đủ lớn để tình huống mục tiêu thực sự hiếm (chỉ 99/5.000 ảnh = 1,98% có đồng thời `motorcycle` và `≥ 2 person` theo metadata, và tỷ lệ ảnh chở đôi thật ước tính chỉ ~0,3%–0,4% toàn kho), đồng thời có sẵn thông tin giấy phép Creative Commons và URL Flickr cho từng ảnh.
- **Cách chốt kho và chống rò rỉ (`split_rule`)**: Chốt cố định toàn bộ 5.000 ảnh làm kho `pool` trước khi chạy. Phương pháp `baseline` dùng metadata nhãn đối tượng của COCO (`instances_val2017.json`) để lọc ứng viên rồi lấy mẫu ngẫu nhiên với `seed = 49`. Phương pháp `proposed` **không truy cập nhãn gốc COCO** trong suốt quá trình tìm kiếm và xếp hạng (`seed = null`, chạy tất định).
- **Nhóm cảnh (`group_id`)**: Nhóm kiểm tra gần trùng trên tất cả 38 ảnh độc nhất được chọn bằng cả embedding CLIP (ngưỡng cosine `≥ 0,92`) và `pHash` (khoảng cách Hamming `≤ 6`), kết quả phát hiện **0 cặp gần trùng** → **38 ảnh thuộc 38 cảnh độc lập** (`scene-01` đến `scene-38`).
- **Quyền sử dụng dữ liệu & mô hình**:
  - Toàn bộ 38 mẫu đã kiểm được kê khai đầy đủ 16 cột kèm mã băm `SHA-256`, URL nguồn, tên giấy phép và ngày kiểm (`2026-11-30`, người kiểm `NHOM-49`) trong [data_manifest.csv](data_manifest.csv). Mọi mẫu đều có `rights_status = allowed`, `approved_use = lab`, `role = pool`.
  - Chính sách chia sẻ tư liệu minh họa tuân thủ chặt giấy phép Creative Commons: các ảnh giấy phép **CC-BY**, **CC-BY-SA**, **CC-BY-NC**, **CC-BY-NC-SA** được đặt `share_allowed = yes`; các ảnh có điều khoản **NoDerivs (`CC-BY-ND`, `CC-BY-NC-ND`)** được đặt bảo thủ `share_allowed = no` khi tạo ảnh ghép minh họa. Do đó, hình minh họa [evidence/examples_grid.png](evidence/examples_grid.png) **chỉ sử dụng các ảnh có `share_allowed = yes`**, còn các tệp lưới xem cục bộ `evidence/blind_review/sheet_*.png` đã được loại trừ qua `.gitignore` để không phân phối lại ảnh `NoDerivs`.
  - Mô hình tiền huấn luyện: **OpenAI CLIP ViT-B/32** (MIT License) và **Ultralytics YOLO11n** (AGPL-3.0, sử dụng cho nghiên cứu/thực hành lab).
- **Giới hạn dữ liệu**: Ảnh COCO chủ yếu thu từ Flickr giai đoạn trước 2014 và thiên về bối cảnh phương Tây, nên số lượng ảnh xe máy chở đôi thực tế trong 5.000 ảnh khá ít (~15–20 ảnh). Ngoài ra, đây là tập ảnh tĩnh nên không có thông tin chuyển động liên khung hình.

### Cài đặt và chạy lại

- **Môi trường thử nghiệm**:
  - Python `3.10`, chạy trên CPU (tái lập được 100% không cần GPU; hoặc chạy nhanh hơn trên Google Colab T4).
  - Thư viện chính: `torch==2.14.1+cpu`, `torchvision==0.29.2`, `clip==1.0`, `ultralytics==8.4.208`, `pillow==12.2.0`, `ImageHash==4.3.2`, `pandas==2.3.3`, `numpy==2.2.6`, `matplotlib==3.10.7`.
- **Trọng số mô hình cục bộ**: `data/models/ViT-B-32.pt` (338 MB) và `data/models/yolo11n.pt` (5,4 MB).
- **Lệnh chạy lại toàn bộ quy trình (có thể chạy trực tiếp khi demo từ thư mục gốc repo)**:
  1. Chạy đối chứng `baseline` (`seed = 49`) và `proposed` (`M = 500`, `K = 20`, dùng cache embedding `data/coco2017/cache/clip_vitb32_val2017.npy` chỉ mất ~56 giây trên CPU):
     ```bash
     python code/run_track_b.py --coco-dir data/coco2017 --out-dir evidence --k 20 --top-m 500 --baseline-seed 49 --yolo-weights data/models/yolo11n.pt --clip-dir data/models
     ```
  2. Kiểm thủ công trên bảng xáo trộn ẩn tên phương pháp `evidence/blind_review/review_labels.csv`, sau đó xuất tự động `selected.csv`, `data_manifest.csv`, `summary_metrics.json` và hình minh họa tuân thủ bản quyền:
     ```bash
     python code/finalize_submission.py --coco-dir data/coco2017 --track-dir . --checked-by "NHOM-49" --access-date 2026-11-30
     ```

### Đối chứng và kết quả

- **Điều kiện so sánh**: Cùng kho `coco-val2017-v1` (5.000 ảnh), cùng `K = 20` kết quả đầu cho mỗi phương pháp, kiểm thủ công theo quy trình **blind review** (gộp 2 danh sách thành **38 ảnh độc nhất**, xáo trộn với `seed = 49` và ẩn tên phương pháp). Hai mẫu xuất hiện ở cả hai danh sách (`coco-000000139099` và `coco-000000038829`) dùng chung đúng 1 nhãn xác minh.
- **Đường dẫn minh chứng**:
  - Bảng kết quả xếp hạng & xác minh: [evidence/selected.csv](evidence/selected.csv)
  - Nhật ký kiểm thủ công blind review (kèm giải thích từng ảnh): [evidence/blind_review/review_labels.csv](evidence/blind_review/review_labels.csv)
  - Bảng kê dữ liệu & bản quyền: [data_manifest.csv](data_manifest.csv)
  - Tổng hợp chỉ số JSON: [evidence/summary_metrics.json](evidence/summary_metrics.json)
  - Cấu hình thử nghiệm: [submission.json](submission.json)
- **Bảng kết quả định lượng (đơn vị đếm: ảnh, `K = 20`)**:

| Phương pháp | Dùng nhãn gốc COCO? | `precision@5` | `precision@10` | **`precision@20` (chính)** | Số nhóm cảnh trong top-20 | Số nhóm cảnh đúng (TP) |
| --- | --- | --- | --- | --- | --- | --- |
| `baseline` (Lọc metadata `motorcycle` + `≥2 person`, `seed=49`) | Có (metadata) | 1/5 (20,0%) | 3/10 (30,0%) | **4/20 (20,0%)** | 20 cảnh | 4 cảnh |
| `proposed` (CLIP Recall + YOLO11n đồng cưỡi + Crop CLIP, `seed=null`) | **Không (chỉ ảnh thô)** | **3/5 (60,0%)** | **4/10 (40,0%)** | **5/20 (25,0%)** | **20 cảnh** | **5 cảnh** |
| **Chênh lệch (`proposed − baseline`)** | — | **+40,0 đpt** | **+10,0 đpt** | **+5,0 đpt** | 0 | **+1 cảnh** |

- **Nhận xét nổi bật**:
  - Dù `proposed` hoàn toàn không dùng nhãn gốc COCO, phương pháp vẫn vượt `baseline` về `precision@20` (**5/20 = 25,0%** so với **4/20 = 20,0%**) và vượt rất mạnh ở nhóm xếp hạng đầu (**3/5 = 60,0%** ở top-5, với hạng `#1` là `coco-000000210394` và hạng `#2` là `coco-000000296649` đều đúng).
  - Đặc biệt, **5 cảnh đúng của `proposed` không trùng bất kỳ cảnh nào trong 4 cảnh đúng của `baseline`** (`coco-000000210394`, `coco-000000296649`, `coco-000000102411`, `coco-000000142324`, `coco-000000142585`), cho thấy phương pháp đề xuất khai phá thêm được nhiều ca hiếm mới mà lọc metadata ngẫu nhiên bỏ lỡ.
  - Từ hạng `#12` đến `#20`, độ chính xác giảm mạnh do độ hiếm tự nhiên của tình huống trong `val2017` (ước tính chỉ còn khoảng 15–20 ảnh đúng trên toàn bộ 5.000 ảnh).

- **Minh họa ca đúng và ca sai (chỉ gồm ảnh `share_allowed = yes`)**:

![Minh họa các ca đúng và ca sai từ các ảnh được phép chia sẻ](evidence/examples_grid.png)

### Phân tích lỗi và bước tiếp theo

Qua kiểm tra các ca `verified = false` trong top-20 của `proposed`, nhóm xác định 3 nhóm lỗi điển hình:

1. **Bẫy chồng khung bao 2D giữa người ngồi xe đỗ và người đứng sát phía sau (lỗi phổ biến nhất)**:
   - *Ví dụ cụ thể*: `coco-000000068093` (hạng `#6`, 1 phụ nữ ngồi trên xe đỗ trên bãi cỏ, 1 người đàn ông đứng chụp ảnh ngay phía sau), `coco-000000299887` (hạng `#7`, người đàn ông ngồi trên xe đỗ trong sân nhà, người phụ nữ đứng sát bên cạnh), `coco-000000467511` (hạng `#9`, 2 người đứng hai bên xe tại trạm xăng).
   - *Nguyên nhân*: Bộ phát hiện khung bao 2D (`YOLO11n`) chỉ biết hình chữ nhật người và xe chồng nhau theo chiều ngang/dọc, không biết chân người thứ hai đang đứng trên mặt đất hay đang ngồi trên yên xe.
   - *Hướng xử lý*: Thay/bổ sung bộ ước lượng khung xương tư thế (**YOLO11n-pose**) để kiểm tra tọa độ khớp hông (`hip`) và khớp gối (`knee`) của cả 2 người nằm trong vùng yên xe thay vì đứng thẳng cạnh xe.
2. **Nhầm người trong ô tô / phản chiếu kính chồng lên khung xe máy**:
   - *Ví dụ cụ thể*: `coco-000000461751` (hạng `#3`, 1 người lái mô tô chạy ngang qua ô tô, hành khách bên trong ô tô và hình phản chiếu trên kính chồng trực tiếp vào vùng khung xe máy).
   - *Hướng xử lý*: Bổ sung ước lượng độ sâu đơn ảnh (*Depth Anything*) hoặc mô hình VLM suy luận trực tiếp trên vùng cắt (như **Qwen2.5-VL-7B** trên GPU T4) với câu hỏi kiểm tra tách biệt từng tiêu chí.
3. **Nhiễu miền dữ liệu (tranh vẽ) và đối tượng tương tự (xe đạp chở đôi)**:
   - *Ví dụ cụ thể*: `coco-000000480021` (hạng `#17`, tranh vẽ cổ điển cảnh 2 người trên mô tô) và `coco-000000038829` (hạng `#18`, 2 học sinh chở nhau trên xe đạp ngay sát cạnh 1 xe tay ga đi 1 mình).
   - *Hướng xử lý*: Tăng trọng số bộ lọc phân loại ảnh thật vs tranh vẽ/áp phích ở tầng 2 và bổ sung kiểm tra lớp `bicycle` để loại trừ cặp người thuộc khung xe đạp gần kề.

### Demo và đóng góp

- **Mã nhóm**: `49` (`group_id = "49"`).
- **Bước chạy lại khi demo**: Chạy lệnh `python code/run_track_b.py --out-dir evidence --baseline-seed 49` (~56 giây trên CPU nhờ cache embedding CLIP) để tái lập chính xác 2 danh sách top-20, sau đó mở `evidence/examples_grid.png` và `evidence/blind_review/review_labels.csv` để đối chiếu kết quả và giải thích ca sai `coco-000000068093` (người đứng sau xe đỗ gây chồng khung bao 2D) và `coco-000000461751` (hành khách/phản chiếu ô tô chồng khung xe máy).
- **Phân công thành viên (2 thành viên — tách vai rõ ràng giữa người chạy hệ thống và người kiểm định blind review)**:
  - **Thành viên 1 : Trần Gia Huy (MSSV:2A202603049) (Hệ thống truy hồi & Tái lập)**: Chuẩn bị kho 5.000 ảnh COCO `val2017`, xây dựng và chạy pipeline đối chứng `baseline` (`seed=49`) vs `proposed` ([code/run_track_b.py](code/run_track_b.py)), gom nhóm cảnh (`group_id`), cấu hình [submission.json](submission.json). **Khi demo**: chạy trực tiếp lệnh tái lập, giải thích kiến trúc 2 tầng Coarse-to-Fine và phân tích ca sai chồng khung bao 2D (`coco-000000068093`, `coco-000000461751`).
  - **Thành viên 2 : Hoàng Gia Bảo (MSSV:2A202603138) (Kiểm định blind review, Bản quyền & Báo cáo)**: Chốt tiêu chí xác minh 3 điều kiện (`verification_rule`), thực hiện **blind review** độc lập 38 ảnh trên bảng ẩn tên phương pháp ([evidence/blind_review/review_labels.csv](evidence/blind_review/review_labels.csv)), kiểm tra bản quyền Creative Commons và xuất [data_manifest.csv](data_manifest.csv), [evidence/selected.csv](evidence/selected.csv), [evidence/examples_grid.png](evidence/examples_grid.png), hoàn thiện báo cáo. **Khi demo**: trình bày kết quả `precision@20` / `precision@5`, quy tắc bản quyền `share_allowed` và giải thích ca sai miền dữ liệu/đối tượng gần giống (`coco-000000480021`, `coco-000000038829`).

