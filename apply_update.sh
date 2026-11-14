#!/usr/bin/env bash
# Cập nhật repo: đặt file nhãn đúng chỗ, dọn file thừa, chạy test, rồi (nếu bạn đồng ý) commit + push.
# Chạy từ THƯ MỤC GỐC repo:  bash apply_update.sh
set -u
cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
echo "== Repo: $(pwd)  | nhánh: $(git branch --show-current 2>/dev/null)"

# 1) Dọn file sinh tự động và đảm bảo .gitignore
find . -name "__pycache__" -type d -not -path "./.git/*" -prune -exec rm -rf {} + 2>/dev/null
rm -rf .pytest_cache
touch .gitignore
for p in "__pycache__/" "*.pyc" ".pytest_cache/"; do grep -qxF "$p" .gitignore || echo "$p" >> .gitignore; done

# 2) Gom file nhãn về data/labels/ (chỉ xóa bản trùng khi nội dung giống hệt)
mkdir -p data/labels
for f in label_review_needed.csv; do
  for old in "./$f" "data/$f"; do
    [ -f "$old" ] && [ "$old" != "data/labels/$f" ] && cmp -s "$old" "data/labels/$f" && rm -f "$old" && echo "đã xóa bản trùng $old"
  done
done
# bảng kết quả guardrail: bản chính nằm ở data/negative_samples/
[ -f guardrail_results.csv ] && [ -f data/negative_samples/guardrail_results.csv ] && rm -f guardrail_results.csv && echo "đã xóa guardrail_results.csv ở gốc (bản chính ở data/negative_samples/)"

# 3) Package có đủ __init__.py không?
[ -f src/smart_receipt/__init__.py ] || touch src/smart_receipt/__init__.py
[ -f tests/__init__.py ] || touch tests/__init__.py

# 4) Chạy test + sinh lại bảng kết quả negative samples
pip install -q pytest >/dev/null 2>&1
echo "== pytest"; python -m pytest tests -q || { echo "Test FAIL - dừng, chưa commit."; exit 1; }
echo "== negative samples"; PYTHONPATH=src python -m tests.run_negative_samples | tail -3
find . -name "__pycache__" -type d -not -path "./.git/*" -prune -exec rm -rf {} + 2>/dev/null; rm -rf .pytest_cache

# 5) Commit + push (script này tự xóa để không bị commit)
rm -f nguyen_w1_update.zip apply_update.sh
git ls-files | grep -E "(__pycache__/|\.pyc$)" | xargs -r git rm -q --cached
git add -A
echo; git status --short
read -r -p "Commit và push lên GitHub nhánh $(git branch --show-current)? [y/N] " ans
if [ "${ans:-N}" = "y" ] || [ "${ans:-N}" = "Y" ]; then
  git commit -m "W1-08/W1-12: assign_Nguyen_80 đồng bộ với nhãn của Thư/Hân, test nhãn, dọn file thừa" && git push -u origin "$(git branch --show-current)"
else
  echo "Chưa push. Khi sẵn sàng: git commit -m '...' && git push"
fi
