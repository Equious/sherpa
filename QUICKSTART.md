# Quick Start Guide

## ✅ Setup Complete!

Your conversational filter system is ready to use.

## 🚀 Start the System

### Option 1: Start Everything (Recommended)
```bash
./start-all.sh
```

This starts both backend and frontend automatically.

### Option 2: Start Manually (Two Terminals)

**Terminal 1 - Backend:**
```bash
cd backend
./run_dev.sh
```

**Terminal 2 - Frontend:**
```bash
cd frontend
./start.sh
```

## 🌐 Access the Application

Open your browser to: **http://localhost:3000**

## 📊 First Test

1. **Choose "Test Dataset"** (10 applications, instant)
2. Click **"Start Filtering"**
3. The AI will ask strategic questions
4. Answer naturally - it will intelligently filter the data
5. Watch the funnel reduce applications in real-time

## 💰 Cost Expectations

- **Test Dataset (10 apps)**: < $0.50 total
- **Full Dataset (2,041 apps)**: ~$8.50 first run, then ~$0.02/message

## 🧪 Testing

Test backend separately:
```bash
cd backend
source venv/bin/activate
python3 test_api.py
```

## 📁 File Locations

- **Backend**: `http://localhost:8000`
- **Frontend**: `http://localhost:3000`
- **Logs**: `backend.log` and `frontend.log`
- **API Key**: `backend/.env`

## 🛠️ Configuration

Edit configs to customize:
- `configs/test.json` - Test dataset configuration
- `configs/ambassador.json` - Full dataset configuration

Change:
- Scoring criteria
- Field mappings
- AI prompts
- Target count

## 🔍 How It Works

1. **Initialize**: System scores all applications using objective criteria
2. **Conversation**: AI asks strategic questions based on data analysis
3. **Filtering**: Your responses trigger smart filters
4. **Refinement**: Funnel narrows from 2,041 → 50 applications
5. **Export**: Get your final filtered list

## 📈 Monitoring

Watch logs in real-time:
```bash
tail -f backend.log frontend.log
```

Check backend status:
```bash
curl http://localhost:8000/health
```

## 🐛 Troubleshooting

### Backend won't start
- Check `backend/.env` has valid ANTHROPIC_API_KEY
- Ensure Python 3.8+ and venv activated
- Check `backend.log` for errors

### Frontend won't start
- Check Node is installed (v16+, preferably v18+)
- Run `npm install` in `frontend/`
- Check `frontend.log` for errors

### API errors
- Verify backend is running on port 8000
- Check API key is valid
- Look at backend logs for details

### Slow performance
- First run scores all apps (~2 min for 2,041)
- Cached runs are instant
- Clear cache: delete `backend/*.parquet`

## 🎯 Next Steps

1. **Test with small dataset** to understand the flow
2. **Switch to full dataset** when ready (2,041 applications)
3. **Refine AI prompts** in config files
4. **Adjust scoring criteria** to match your priorities
5. **Export results** when you reach your target

## 📚 Documentation

- `README.md` - General overview
- `SYSTEM_OVERVIEW.md` - Complete architecture
- `FRONTEND.md` - Frontend design details
- `backend/app/` - Backend code documentation

## 🎨 Features

✅ AI-guided conversational filtering
✅ Real-time data funnel visualization
✅ Transparent reasoning for every decision
✅ Cost-optimized ($8.50 vs $70+ for naive approach)
✅ Cached scoring for instant subsequent runs
✅ JSON-configurable for any dataset
✅ Test dataset for rapid iteration
✅ Production-ready interface

## 🆘 Getting Help

If you encounter issues:
1. Check the logs (`backend.log`, `frontend.log`)
2. Review `SYSTEM_OVERVIEW.md` for architecture details
3. Test backend separately: `python3 test_api.py`
4. Verify API key and dependencies

---

**Ready to filter 2,041 applications down to 50!** 🚀
