# Waaris Vaani — Demo Recording Notes (1-Page Script)

> Keep Chrome open at `http://localhost:3000` (360×640 mobile DevTools or phone).  
> Fallback if mic fails at any step: tap **नमूना 1** or **टाइप करें**, or open `http://localhost:3000/demo`.

---

## Step-by-Step Recording Sequence (~2 min 45 s)

| # | Screen | Exact Action / Mic Phrase | Expected On-Screen Result | Fallback if Mic Fails |
|---|---|---|---|---|
| 1 | `/` Welcome | Show Hindi welcome screen + demo-mode banner. Tap **हाँ, शुरू करें**. | Navigates to `/setup`. | — |
| 2 | `/setup` | Keep **पत्नी** selected. Say or type `Ramlal`. Tap **आगे बढ़ें**. | Creates case, opens Narrate screen. | Type `Ramlal`. |
| 3 | Narrate | Tap giant mic and say:<br>*"Mere pati Ramlal ji guzar gaye. Do bete, Suresh aur Mahesh, ek beti Geeta, uski shaadi Kanpur mein hui. Saas abhi hain."* | Live transcript appears → Family Tree shows 4 persons (Suresh, Mahesh, Geeta in Kanpur, Mother unnamed & flagged). Read-back speaks in Hindi. | Tap **नमूना 1 (Ramlal)**. |
| 4 | Review (Correct) | Tap **हाँ, बदलना है**, say or type:<br>*"Nahi, Mahesh chhota hai"* | Only Mahesh updates to **छोटा** (`younger`) and Suresh to **बड़ा** (`elder`). | Type `Nahi, Mahesh chhota hai` and tap **भेजें**. |
| 5 | Review (Question) | Question card asks: *"माँ का नाम क्या है?"*<br>Answer: `Kamla` | Question closes; Mother updates to `Kamla`. | Type `Kamla` and tap **भेजें**. |
| 6 | Confirm → Docs | Check operator acknowledgement, tap **ठीक है**. | Opens `/case/:id/documents` with Heir Table, Checklist, and Hindi Affidavit + verification banner. | — |
| 7 | Escalation | Open `/demo` → tap **4. जटिल मामला (गोद लिया बेटा)** (or narrate *"Ek beta Raju hai jo god liya hua hai"*). | Escalation screen: *"इस मामले में ऑपरेटर या वकील से सलाह लेना ज़रूरी है।"* + Print button. | Tap button 4 on `/demo`. |
| 8 | Privacy | Tap **मेरी जानकारी हटा दो**. | `DELETE /api/cases/:id` returns `204` and returns to Welcome screen. | — |
