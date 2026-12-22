# Fresh spend attestation amendment

Attestation do người dùng cung cấp đã được đóng băng: project `causal_builder`, spend `$5.87`, hard limit `$18.00`, headroom `$12.13`, reset sau 3 ngày.

Budget gate đạt: headroom lớn hơn internal smoke stop `$0.10` và projected 12-call cost `$0.047274`.

Checkpoint này không gọi API và không tự cấp quyền thực thi. Artifact DENY trước đó được giữ nguyên; bước kế tiếp là authorization successor cho đúng 12 smoke calls.
