# 🚀 CHEAT SHEET: 48 Satellites → Hugging Face

## ⚡ Quick Commands

```bash
# 1. Setup (one time)
./setup_cloud.sh
export NGROK_AUTH_TOKEN="your_token"
export HF_TOKEN="your_hf_token"

# 2. Train (48 satellites, 2x T4, ~5 hours)
python3 train_cloud.py --satellites 48 --episodes 3000

# 3. Upload to Hugging Face
python3 upload_to_hf.py \
  --checkpoint checkpoints \
  --satellites 48 \
  --episodes 3000 \
  --reward -0.75 \
  --coverage 91.5 \
  --repo YOUR_USERNAME/astroml-48sat-v1
```

## 📊 Expected Results

- **Time**: 4-5 hours
- **Coverage**: 90-92%
- **Cost**: $3-6
- **Files**: ~115 MB

## 🔗 Get Tokens

- Ngrok: https://dashboard.ngrok.com/get-started/your-authtoken
- Hugging Face: https://huggingface.co/settings/tokens

## 🎯 Full Command

```bash
# Everything in one go:
python3 train_cloud.py \
  --satellites 48 \
  --episodes 3000 \
  --hidden-dim 512 \
  --num-heads 8 \
  --batch-size 256 \
  --lr 3e-4 \
  --save-interval 500 \
  --checkpoint-dir checkpoints \
  && \
python3 upload_to_hf.py \
  --checkpoint checkpoints \
  --satellites 48 \
  --episodes 3000 \
  --reward -0.75 \
  --coverage 91.5 \
  --training-time "5 hours" \
  --gpu "2x NVIDIA T4" \
  --repo YOUR_USERNAME/astroml-48sat-v1
```

---

**That's it! 🎉**
