export function planLabels(tr:(th:string,en:string)=>string){
 const labels:Record<string,string>={
 day:tr('ภายในวัน','Day'),swing:tr('สวิง','Swing'),position:tr('ระยะยาว','Position'),
 up:tr('ขาขึ้น','Uptrend'),down:tr('ขาลง','Downtrend'),volatile:tr('ผันผวนสูง','High volatility'),range:tr('ในกรอบ','Range'),
 trend:tr('แนวโน้ม 1D / 4H','1D / 4H trend'),technical:tr('EMA, MACD, RSI และ Bollinger','EMA, MACD, RSI and Bollinger'),
 structure:tr('โซนแนวรับ','Support zone'),flow:tr('แรงซื้อและสมุดคำสั่ง','Buy pressure and order book'),
 alignment:tr('แนวโน้มตรงกัน ≥4 กรอบ','At least four bullish frames'),news:tr('ข่าวและเหตุการณ์','News risk'),
 cost:tr('ผลตอบแทนหลังต้นทุน','After-cost reward'),btc:tr('BTC ลงแรงและสัมพันธ์สูง','Correlated BTC decline'),
 score:tr('คะแนนต่ำกว่า 70','Score below 70'),missing:tr('แหล่งข่าวไม่ครบ','Feed incomplete'),
 quiet:tr('ไม่พบข่าวใหม่ที่รับทันเวลาใน 1 ชม.','No timely news in the last hour'),recent:tr('พบข่าวใน 1 ชม.','Recent news'),
 HOLD:tr('รอก่อน','Hold'),WAIT_CONFIRM:tr('รอยืนยัน','Awaiting confirmation'),TRACKING:tr('ติดตามผลสมมติ','Tracking'),
 EXIT_PENDING:tr('รอราคาขาออก','Exit pending'),CLOSED:tr('ปิดการติดตาม','Closed'),CANCELLED:tr('ยกเลิก','Cancelled'),
 EXPIRED:tr('หมดอายุ','Expired'),INTERRUPTED:tr('ข้อมูลขาดช่วง','Interrupted'),stop:tr('จุดหยุด','Stop'),
 tp3:'TP3',time:tr('ครบเวลา','Time limit'),restart:tr('เริ่มระบบใหม่','Restart'),gap:tr('ราคาขาดช่วง','Quote gap'),pause:tr('พัก','Pause')}
 const guidance:Record<string,string>={
  cost:tr('รอผลตอบแทนสุทธิที่ TP2 อย่างน้อย 1.25 เท่าของความเสี่ยงและสเปรดไม่เกิน 5 bp','Wait for TP2 reward/risk ≥1.25 and spread ≤5 bp.'),
  flow:tr('รอให้ทั้งปริมาณซื้อเชิงรุกและมูลค่าฝั่งเสนอซื้อเหนือกว่าฝั่งขาย','Wait for buyers to lead in both taker volume and displayed depth.'),
  news:tr('รอแหล่งข่าวครบและพ้นช่วงเฝ้าระวัง 1 ชั่วโมง','Wait for complete news coverage and the one-hour monitoring period.'),
  score:tr('คะแนนรวมยังต่ำกว่าเกณฑ์วิจัย 70 คะแนน','The score is below the 70-point research threshold.'),
  down:tr('แนวโน้มหลักยังเป็นขาลง จึงงดจำลองฝั่งซื้อ','A downtrend blocks hypothetical long entries.'),
  volatile:tr('ความผันผวนรายชั่วโมงสูงเกินเกณฑ์','Hourly volatility exceeds the limit.'),
  btc:tr('ราคาสัมพันธ์กับ BTC สูงและ BTC ลดลงเกิน 1% ในชั่วโมงล่าสุด','High BTC correlation while BTC fell over 1% in the last closed hour.')
 }
 return {labels,guidance}
}
