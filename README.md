# Quá trình Poisson (Poisson Process)

Bài tập lớn môn **Thống kê ứng dụng**, phần *Stochastic Process*, đề số 4: Poisson process.

Bài gồm 4 phần theo yêu cầu: định nghĩa · khác biệt so với các quá trình ngẫu nhiên khác · 3 ứng dụng thực tế trên dữ liệu thật · code Python tự cài đặt và demo.

## Quy ước: không dùng hàm có sẵn

Nguồn ngẫu nhiên duy nhất là `numpy.random.Generator.random()`, sinh U ~ Uniform(0, 1).
Mọi thứ khác đều **tự cài đặt**:

- Phân phối Exp: dùng nghịch đảo hàm phân phối.
- Phân phối Poisson: dùng thuật toán Knuth và phương pháp nghịch đảo tuần tự.
- Phân phối chuẩn: dùng Box–Muller.
- Các quá trình và các kiểm định (PMF, χ², KS, Var/Mean, hàm gamma không đầy đủ).

**Không dùng:** `np.random.poisson`, `np.random.exponential`, `scipy.stats.*`, `random.expovariate`.
scipy chỉ xuất hiện trong `code/tests/` để đối chiếu, chứng minh code tự viết cho kết quả đúng.

## Cấu trúc

```
code/
  rng.py               Sinh Exp, Poisson (Knuth / nghịch đảo), Bernoulli, Normal (Box–Muller) từ U(0,1)
  poisson_process.py   4 thuật toán mô phỏng:
                         A. cộng dồn khoảng chờ   B. điều kiện Uniform
                         C. xấp xỉ Bernoulli      D. thinning (λ(t) thay đổi)
                       + gộp (superposition), tách (split)
  validation.py        PMF/CDF/SF, MLE kèm khoảng tin cậy, Var/Mean, χ² GOF, KS (tự cài đặt)
  demo_core.py         Hình lý thuyết: quỹ đạo, moment, phân phối, so sánh quá trình, nghịch lý xe buýt
  app_alpha.py         Ứng dụng 1: hạt alpha, Rutherford & Geiger (1910)
  app_earthquake.py    Ứng dụng 2: động đất USGS 1996–2026, loại dư chấn Gardner–Knopoff
  app_ssh.py           Ứng dụng 3: SSH honeypot 2025, bộ phát hiện tấn công dựa trên Poisson
  demo_live.py         Demo tương tác: thanh trượt λ, T; nút "Attack!"; nút "Bus paradox"
  fetch_data.py        Tải và chuẩn bị dữ liệu vào data/
  run_all.py           Chạy lại toàn bộ: test, hình và 3 ứng dụng
  tests/test_against_scipy.py   27 kiểm tra: đối chiếu với scipy và với lý thuyết
data/                  Dữ liệu đã chuẩn bị (xem phần Nguồn dữ liệu)
figures/               Tất cả hình do code sinh ra
slides/                Poisson_Process.pptx (25 slide theo template HUST, có ghi chú lời thoại) + build_slides.py
```

## Cách chạy

Yêu cầu Python ≥ 3.10.

```bash
pip install -r requirements.txt
python code/fetch_data.py      # chỉ cần nếu thư mục data/ trống (cần internet)
python code/run_all.py         # test + toàn bộ hình + 3 ứng dụng
python code/demo_live.py       # demo tương tác (mở cửa sổ matplotlib)
python slides/build_slides.py  # dựng lại slide từ các hình (cần file template, xem dưới)
```

`build_slides.py` dựng slide trên template HUST của giảng viên (`Chủ đề bài tập lớn.pptx`, đặt ở thư mục gốc).
File template này **không** được đưa vào repo.

## Kết quả chính

| | Kết quả |
|---|---|
| Kiểm chứng code | 27/27 kiểm tra PASS. PMF, χ², KS tự cài khớp scipy đến sai số 10⁻⁹ |
| ☢️ Hạt alpha | λ̂ = 3,872 hạt / 7,5 s. χ² p = 0,23, Var/Mean = 0,955: **khớp Poisson** |
| 🌍 Động đất M ≥ 7 | Dữ liệu thô sát ngưỡng (KS p = 0,047). Sau khi loại dư chấn: χ² p = 0,17, KS p = 0,34, **khớp Poisson**, λ̂ = 13,9 trận/năm |
| 🔐 SSH | Traffic thô có Var/Mean = 122 (không phải Poisson). Bộ phát hiện bắt được đợt botnet 11–14/08/2025 (p ≈ 10⁻²⁹⁴). Tỷ lệ báo động giả mô phỏng khớp lý thuyết |

## Nguồn dữ liệu

- **Rutherford, E., Geiger, H. (1910).** *Phil. Mag.* 20, 698–707. Bảng 2608 khoảng × 7,5 s, tổng 10.097 hạt.
- **USGS ANSS ComCat**, https://earthquake.usgs.gov (public domain). Lấy các trận M ≥ 6 từ 12/1996 đến 11/2026.
- **Boiko, V., Niiakyi, O.** *A 4-Month Dataset of SSH Botnet Interactions and Command Payloads.* Zenodo, doi:10.5281/zenodo.19629700 (CC-BY 4.0). Thời gian thu thập 27/07 – 14/11/2025.

## Tài liệu tham khảo

Ross, *Introduction to Probability Models* (2019) · Gardner & Knopoff, BSSA 64(5) (1974) ·
Lewis & Shedler, Naval Res. Logistics Q. 26(3) (1979) · Knuth, *TAOCP* Vol. 2 · Press et al., *Numerical Recipes* (2007).
