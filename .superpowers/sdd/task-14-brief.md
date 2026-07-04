### Task 14: README 涓庢枃妗?
**Files:**
- Create: `README.md`

- [ ] **Step 1: 鍐欏叆 README.md**

```markdown
# Amazon Monitor 鈥?澶?Agent 鏁版嵁鐩戞帶绯荤粺

鍩轰簬 Playwright 娴忚鍣ㄨ嚜鍔ㄥ寲 + 澶?Agent 鍗忎綔鏋舵瀯鐨勪簹椹€婂晢鍝?搴楅摵鏁版嵁鐩戞帶绯荤粺銆?
## 鍔熻兘

- **鍟嗗搧鐩戞帶**锛氶€氳繃 ASIN 鎴栧晢鍝侀摼鎺ョ洃鎺у崟浠跺晢鍝?- **搴楅摵鐩戞帶**锛氶€氳繃搴楅摵閾炬帴鐩戞帶搴楅摵涓嬫墍鏈夊晢鍝?- **鍏ㄧ淮搴︽暟鎹?*锛氫环鏍笺€佸簱瀛樸€丅SR銆佽瘎鍒嗐€佽瘎璁烘暟銆丩isting 璇︽儏
- **鍙樺寲妫€娴?*锛氳嚜鍔ㄥ姣斿巻鍙叉暟鎹紝鐢熸垚鍙樺寲浜嬩欢
- **澶氭笭閬撻€氱煡**锛氭湰鍦版棩蹇?+ 閭欢 + Webhook锛堜紒涓氬井淇?Slack锛?- **鐏垫椿璋冨害**锛氭瘡涓洃鎺т换鍔¤嚜瀹氫箟閲囬泦闂撮殧

## 蹇€熷紑濮?
```bash
# 瀹夎渚濊禆
pip install -r requirements.txt
playwright install chromium

# 閰嶇疆锛堝彲閫夛細璁剧疆鐜鍙橀噺鎴?.env 鏂囦欢锛?export AMZ_LOG_LEVEL=INFO
export AMZ_SMTP_HOST=smtp.example.com

# 娣诲姞鐩戞帶
python cli.py add --url "https://www.amazon.com/dp/B0EXAMPLEASIN" --interval 360

# 鍚姩瀹堟姢杩涚▼
python cli.py daemon

# 鏌ョ湅鐘舵€?python cli.py status
```

## 椤圭洰缁撴瀯

```
amazon_monitor/
鈹溾攢鈹€ agents/          # Agent 瀹炵幇锛圔ase, Scheduler, Orchestrator, Scraper, Parser, Analyzer, Notifier锛?鈹溾攢鈹€ core/            # 鏍稿績缁勪欢锛圥roxyManager, BrowserPool, CaptchaHandler锛?鈹溾攢鈹€ models/          # 鏁版嵁妯″瀷锛圫QLAlchemy ORM锛?鈹溾攢鈹€ services/        # 鏈嶅姟灞傦紙StoreService, URLParser锛?鈹溾攢鈹€ notifiers/       # 閫氱煡娓犻亾锛圠og, Mail, Webhook锛?鈹溾攢鈹€ cli.py           # 鍛戒护琛屽伐鍏?鈹溾攢鈹€ config.py        # 鍏ㄥ眬閰嶇疆
鈹斺攢鈹€ main.py          # 鍏ュ彛
```

## 閰嶇疆

閫氳繃鐜鍙橀噺鎴?`.env` 鏂囦欢閰嶇疆锛堝墠缂€ `AMZ_`锛夛細

| 鍙橀噺 | 榛樿鍊?| 璇存槑 |
|------|--------|------|
| AMZ_DATABASE_URL | sqlite:///./amazon_monitor.db | 鏁版嵁搴撹繛鎺?|
| AMZ_PROXY_LIST | "" | 浠ｇ悊鍒楄〃锛堥€楀彿鍒嗛殧锛?|
| AMZ_REQUEST_DELAY_MIN | 3.0 | 璇锋眰鏈€灏忓欢杩?绉? |
| AMZ_REQUEST_DELAY_MAX | 8.0 | 璇锋眰鏈€澶у欢杩?绉? |
| AMZ_MAX_RETRIES | 3 | 閲囬泦鏈€澶ч噸璇曟鏁?|
| AMZ_BROWSER_HEADLESS | true | 鏄惁鏃犲ご妯″紡 |
| AMZ_SMTP_HOST | "" | SMTP 鏈嶅姟鍣?|
| AMZ_WEBHOOK_URL | "" | Webhook 鍦板潃 |
| AMZ_LOG_LEVEL | INFO | 鏃ュ織绾у埆 |
```

- [ ] **Step 2: 鎻愪氦**

```bash
git add -A
git commit -m "docs: add README and usage examples"
```

---
