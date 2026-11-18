# Git Hooks tự động chạy test

Khi bật hook này, mỗi lần gõ `git commit`, Git sẽ tự chạy toàn bộ `pytest tests -q`. Nếu có bất kỳ test nào fail, commit sẽ bị chặn lại để sửa trước.

## Cách bật (chạy 1 lần trên mỗi máy)

```powershell
git config core.hooksPath .githooks
```

Nếu dùng macOS/Linux, cấp thêm quyền thực thi:
```bash
chmod +x .githooks/pre-commit
```

## Tạm bỏ qua hook trong trường hợp khẩn cấp
Nếu đang cần commit gấp khi test của mô-đun khác chưa sửa xong:
```powershell
git commit --no-verify -m "thong diep commit"
```

## Cách tắt
```powershell
git config --unset core.hooksPath
```
