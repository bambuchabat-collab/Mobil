# Number popularity, jackpot sharing and ticket selection in pari-mutuel lotteries

Scope: what research shows about choosing numbers to raise **expected winnings** (not the chance of winning) in pari-mutuel lotto games, effect sizes, wheeling/coverage designs, and how this maps onto TIPOS games (Extra výplata 6 z 27 + 1 z 7, Loto 5 z 35, Všetko alebo nič 11 z 22). Researched 30 Nov 2026.

Source-quality legend: **[P]** = primary text read (full paper/PDF or official/primary record); **[A]** = only abstract/bibliographic record seen; **[S]** = secondary source only (survey, press, blog); **[OWN]** = my own exact computation (method given so it can be reproduced); **[PROJ]** = numbers taken from this repository's own earlier analysis files (methodology not re-audited here).

---

## Q1. Classic studies: who proved what

### Takeaway
The literature agrees on one point. Every combination has the same chance of being drawn, but players' choices are far from uniform. So in any **pari-mutuel** tier, avoiding popular numbers and patterns raises the expected payout **per win** without changing the probability of winning. Estimated gains range from about +15–30% per unpopular number (Canadian 6/49) to about 2x total expected winnings (UK, maximum-entropy estimate). Model-based figures of 1.5–2.25x exist, but none of these studies shows a reliable profit from number choice alone.

### Cited Findings
- **Thaler & Ziemba (1988)**, "Anomalies: Parimutuel Betting Markets: Racetracks and Lotteries", *J. Economic Perspectives* 2(2):161–174, DOI [10.1257/jep.2.2.161](https://doi.org/10.1257/jep.2.2.161). This is the standard review. Its lottery content is reproduced and updated almost word for word in Ziemba's 2020 survey (below), which I read in full. The JEP PDF itself returned HTTP 403, so the JEP-specific wording is **[S]** via Ziemba 2020. — [Scilit record](https://scilit.com/publications/49435b79d63d76343e388507fbadc288)
- **Ziemba (2020)**, "Parimutuel betting markets: racetracks and lotteries revisited", LSE Systemic Risk Centre DP 103 **[P]** — [PDF](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf):
  - "Given that all numbers are equally likely, no system can be developed that will improve the likelihood of winning". With pari-mutuel payoffs, though, unpopular numbers mean sharing with fewer winners, and "if some numbers are sufficiently unpopular, bets with positive expected return may exist despite the lottery's low payout rate." (pp. 34–35)
  - **Ziemba, Brumelle, Gautier & Schwartz (1986), *Dr Z's 6/49 Lotto Guidebook*** (Canadian 6/49, cited as ZBGS). The unpopular numbers stayed "virtually the same ones year to year". They "tended to be high numbers (non-birthdays, etc.) and those ending in 0s, 9s and 8s". A regression on actual payoffs gave the 12 most unpopular as **32, 29, 10, 30, 40, 39, 48, 12, 42, 41, 38, 18**, which were **15–30% less popular than average**. The most popular number, **7**, was picked **"nearly 50% more often than the average number."** (p. 35; the PDF text extraction shows "1530%", which is the en-dash range 15–30%.)
  - ZBGS: "expected returns of **$1.50 without carryover and up to $2.25 with carryover** per dollar bet are possible". Footnote 10 says this figure comes from the **model** expected return = 0.45·F1·…·F6, where Fi is the ratio of the equal-popularity to the actual popularity of each chosen number. It is a multiplicative number-level model, not an observed payout. (p. 35)
  - **MacLean, Ziemba & Blazenko (1992)** (*Management Science*): even with a positive edge, "lotteries are an impractical way for modestly endowed investors to enhance their long-term wealth … millions of years of wagering are required on average to have high confidence of winning." Their illustrative 6/49 case has an **18.1% edge** and a **Kelly bet of 0.00000011 of wealth**, which means **11 tickets per draw for a $10M bankroll**. (pp. 35–36, Table 5)
  - **Chernoff (1980, 1981)**, Massachusetts 4-digit numbers game (0000–9999): "numbers with 0s, 9s and to a lesser extent 8s tended to be unpopular … by concentrating on the unpopular numbers, bets with a positive expected return were possible." (p. 34)
  - **Clotfelter & Cook (1991, *Selling Hope*)**, using three days of 1986 data from Maryland's 3-digit game: **333 was 9.93x** more common than average. The seven most popular were all triples (333, 777, 555, 444, 888, 666, 999), each **≥5x** average. The least popular, **092, was 0.23x** average, and 086, 887, 884 and 968 were each 0.25x. In Maryland's 6/40 lotto, **1-2-3-4-5-6 was picked "over 2000 times more frequently than the average pick"**. Had it been drawn, each winner "would have collected only **$193.50**". (pp. 34–35, fn. 9)
  - **Stern & Cover (1989)**, maximum-entropy estimate: the ten most unpopular numbers were **20, 30, 38, 39, 40, 41, 42, 46, 48, 49** and the six most popular were **3, 7, 9, 11, 25, 27**. (p. 35) **[S]**
  - **Cook & Clotfelter (1993)**, "The peculiar scale economies of lotto", *AER*: players judge their chance of winning by how often *someone* wins. That gives jackpot sales scale economies and explains game-matrix choices (Delaware 1 in 974,000 vs California 1 in 22,957,480 in 1990). (p. 36) **[S]**
- **Chernoff (1981)**, "How to beat the Massachusetts numbers game", *Mathematical Intelligencer* 3:166–172, DOI [10.1007/BF03022976](https://doi.org/10.1007/BF03022976) **[A]**. The abstract says the gambler must cope with the state's **40% take**, **gambler's ruin** and **regression to the mean**, and that "**subsequent experience proved disappointing**". So the paper edge did not survive real play. — [Springer](https://link.springer.com/article/10.1007/BF03022976)
- An independent 1970s attempt: Harvard physics graduate students ran a numbers-game system that made "a $400 profit in its first nine weeks". — [Harvard Crimson, 15 Oct 1976](https://api.thecrimson.com/article/1976/10/15/physics-students-bet-on-numbers-beat) **[S]**
- **Haigh (1997)**, "The statistics of the National Lottery", *JRSS A* (vol. 160(2):187–206 recalled from memory and not verified; DOI verified), DOI [10.1111/1467-985X.00056](https://doi.org/10.1111/1467-985X.00056) **[A]**. It tests the randomness of draws and shows that the combinations gamblers choose are "far from random", with UK and other-country data showing some combinations are much more popular. — [record](https://zendy.io/title/10.1111/1467-985x.00056)
- **Haigh (2004)**, "The UK National Lottery – a guide for beginners", *Plus* magazine **[P]**, by the same author with UK 6/49 data. Over the first 850 draws, draws with **three consecutive numbers** (40 occasions) produced **~88 jackpot winners vs ~135 expected**. Draws with a **consecutive pair** (406 occasions) had **~25% fewer jackpot winners than expected**. Draws with **three or more numbers above 40** (58 occasions) had **fewer than half the expected jackpot winners**. — [Plus](https://plus.maths.org/content/comment/3243)
- **Henze (1997)**, "A statistical and probabilistic analysis of popular lottery tickets", *Statistica Neerlandica* 51(2):155–163, DOI [10.1111/1467-9574.00047](https://doi.org/10.1111/1467-9574.00047) **[A]**. Data: **2,588 popular tickets** for the German 6/49 draw of 16 Oct 1993 (Baden-Württemberg). Many reproduce **past winning numbers**, and most of the rest were chosen for **visual patterns** on the slip. — [IDEAS](https://ideas.repec.org/a/bla/stanee/v51y1997i2p155-163.html)
- **Henze & Riedwyl (1998)**, *How to Win More: Strategies for Increasing a Lottery Win* (A K Peters/CRC) **[S]**. Via Haigh's summary: Riedwyl had **one full week of Swiss Lotto player choices**. The average combination was picked **about twice**, but some types were far more popular: previous winning combinations, winning combinations from **neighbouring countries' lotteries**, straight lines, zig-zags and symmetrical slip patterns, and last week's winners **±1**. Riedwyl's rule of thumb is to pick randomly and keep only combinations with **sum ≥ 177**, **3–5 numbers on the slip's edge**, and no single cluster or six fully isolated numbers, which still leaves **>1.5 million** combinations (6/49). — [Plus / Haigh](https://plus.maths.org/content/comment/3243); [book record](https://n.gst.elementfx.com/dl/how-to-win-more-strategies-for-increasing-a-lottery-win)
- **Simon (1998)**, "An Analysis of the Distribution of Combinations Chosen by UK National Lottery Players", *J. Risk and Uncertainty* 17(3):243–276 **[A]**. It fits a new choice model to the actual distribution of combinations for **one UK draw** and discusses the expected value of tickets for different player types. Note that the brief says "Simon (1999)", but the journal issue is 1998 and Wang et al. cite it as 1999. — [IDEAS](https://ideas.repec.org/a/kap/jrisku/v17y1998i3p243-76.html); [EUI thesis](https://cadmus.eui.eu/handle/1814/5066)
- **Farrell, Hartley, Lanot & Walker (2000)**, "The demand for lotto: the role of conscious selection", *J. Business & Economic Statistics* 18(2):228–241 **[A]**. Players do not choose numbers uniformly ("conscious selection"), and demand models built on expected value must allow for it. — [IDEAS](https://ideas.repec.org/a/bes/jnlbes/v18y2000i2p228-41.html); [Lancaster](https://eprints.lancs.ac.uk/id/eprint/45201/)
- **Cox, Daniell & Nicole (1998)**, "Using maximum entropy to double one's expected winnings in the UK National Lottery", *The Statistician* (JRSS D) 47(4):629–641/642 **[A]**. Using winner counts in the 3-, 4- and 5-match tiers and sales over the **first 113 draws**, they estimated the popularity of all ~14 million combinations and concluded that unpopular combinations can **double expected winnings**. The press release adds that this "is not enough to make a profit in the UK lottery at present". — [EconBiz](https://www.econbiz.de/Record/using-maximum-entropy-to-double-one-s-expected-winnings-in-the-uk-national-lottery-cox/10007348112); [Southampton eprint](https://eprints.soton.ac.uk/250895); [press release 98/201](https://web-archive.southampton.ac.uk/www.hpcc.ecs.soton.ac.uk/lottery/201.html) (the release returned 403 to me; its content is **[S]** via search snippet)
- **Baker & McHale (2009)**, *JRSS A* 172(4):813–834: conscious selection complicates the joint distribution of prize-winner counts across tiers, and they model it empirically. — [IDEAS](https://ideas.repec.org/a/bla/jorssa/v172y2009i4p813-834.html) **[A]**
- **Baker & McHale (2011)**, "Investigating the behavioural characteristics of lottery players by using a combination preference model for conscious selection", *JRSS A* 174(4):1071–1086 **[A]**. A model based on **preferences for individual numbers does not fit** the observed long-tailed distributions of winner counts. A 3-parameter model where players favour **clusters of similar combinations** fits, and reproduces the cross-tier correlations. It is applied to UK Lotto vs Spain's El Gordo de la Primitiva. — [IDEAS](https://ideas.repec.org/a/bla/jorssa/v174y2011i4p1071-1086.html); [Salford repository](https://salford-repository.worktribe.com/output/1446325/investigating-the-behavioural-characteristics-of-lottery-players-using-a-combination-preference-model-for-conscious-selection)
- **Wang, Potter van Loon, van den Assem & van Dolder (2016)**, "Number preferences in lotteries", *Judgment and Decision Making* 11(3):243–259, DOI [10.1017/S1930297500003089](https://doi.org/10.1017/S1930297500003089) **[P]**. This is the largest modern micro-dataset: **5,108,343 Dutch Lotto (6/45) combinations** from 131,407 online players over **175 draws** (Apr 2010–Dec 2012), plus a casino game. Detailed numbers are in Q2. — [Cambridge](https://www.cambridge.org/core/journals/judgment-and-decision-making/article/number-preferences-in-lotteries/47BA27051627CEED421AD3AEE255521E)

### Inferences
- The number-level multiplicative model behind ZBGS's "$1.50–$2.25 per $1" probably **overstates** the attainable edge. Baker & McHale (2011) show that popularity runs at the level of *combinations and clusters*, not independent numbers, so a "product of six unpopular numbers" can still land in a popular pattern (e.g., 40-41-42-43-44-45; see Q2). Cox et al.'s "about 2x" is a combination-level estimate and is the more defensible upper-range figure for a well-chosen ticket.
- The Chernoff abstract ("subsequent experience proved disappointing") and the MacLean–Ziemba–Blazenko result agree. A paper edge from popularity is fragile (crowds adapt or the edge is small) and, at lotto odds, practically unusable for bankroll growth.

### Gaps
- I could not read full texts of Thaler & Ziemba (1988 JEP, 403), Haigh (1997), Henze (1997), Simon (1998), Farrell et al. (2000), Baker & McHale (2009/2011) or Cox et al. (1998). Their headline effect sizes come from abstracts, the Ziemba 2020 survey or Haigh's Plus article.
- *Dr Z's 6/49 Lotto Guidebook* (1986) itself was not accessible. Its figures are **[S]** via Ziemba (2020).
- I found no published figure for the exact German "1-2-3-4-5-6 per draw" count from Henze & Riedwyl.

---

## Q2. Which numbers and patterns are over-played, by how much, and famous shared-jackpot cases

### Takeaway
Players over-pick **small numbers (1–31, especially 1–12, birthdays)**, **7** (and 3, 5, 11), odd and prime numbers, numbers in the **centre of the slip**, and above all **visual or arithmetic patterns**: full rows, columns, diagonals, multiples (7-14-21…), 1-2-3-4-5-6, famous sets (the "Lost" numbers, the lottery logo, "most-drawn" lists), past winners and neighbouring-country winners. Individual numbers vary only about ±20–25% around average. Specific pattern combinations, though, are played **hundreds to thousands of times** more often than average, and when one is drawn the jackpot splits among tens to hundreds of winners. Players **under-pick consecutive pairs and triples inside otherwise "random-looking" tickets**, high numbers, round numbers and multiples of 10.

### Cited Findings
**Individual numbers (Dutch Lotto 6/45, 5.1M combinations)** — [Wang et al. 2016](https://doi.org/10.1017/S1930297500003089) **[P]**
- Uniform expectation is 13.3% per number. Most popular: **11 (16.5%)** and **7 (16.3%)**. Least popular: **37 (10.3%)** and **38 (10.5%)**. Players "have a tendency to pick small numbers". Numbers that "consistently rank among the favorites include 3, 5, 8, and 11", and "lottery studies find that 7 is among the most" popular, without exception.
- Players prefer odd over even numbers (13.5% vs 13.1%), primes over non-primes among the odd numbers (14.0% vs 13.0%), and non-round over round numbers / multiples of ten (13.2% vs 12.7%).
- **Personally meaningful numbers**: in the Lotto logit regression (Table 2, average marginal effects), players are "approximately **7 percentage points** more likely" to pick their **day of birth** and **year of birth** (last two digits). Against a 13.3% base, that is roughly +50% for one's own numbers. **Month of birth** and **age** are "about half as strong". Postal-code digits add 0.30/0.24 pp, and current date, draw date and jackpot size are significant but small. In the casino game the equivalent effects are 4.7 pp (day) and 3.3 pp (year), and the current date adds 0.15 pp.
- **Slip centre**: numbers in the centre of the Lotto form are **5–13% more likely** to be picked (casino game: 22–40%).
- **Recent draws**: overall, numbers from the previous draw are chosen **less** often. **Frequent players avoid** recent winners (gambler's fallacy), while **infrequent players chase** them (hot hand). Numbers drawn 3–4 times in the previous six draws are relatively popular. The authors call these effect sizes "relatively small".
- **Order and spacing**: medium gaps between sorted numbers are over-represented and very small or very large gaps under-represented, meaning players "spread their numbers relatively evenly". 33.6% of casino combinations were entered in ascending order vs 4.88% expected.
- **Online default**: the online system pre-fills a **random combination**, and the authors infer that frequent players use the random generator more.

**Combinations (same data, Table 5)** — counts over 175 draws out of 5,108,343 entries. Under uniform choice each combination would be entered about **0.63 times** in total **[OWN: 5,108,343 / C(45,6) = 5,108,343 / 8,145,060]**.
- 04-08-15-16-23-42 ("Lost" TV series): **3,190** entries (~**5,100x** uniform)
- 02-07-09-13-28-33 ("most frequently drawn" per a website): **2,909**
- 02-06-15-24-37-45 (numbers in the Lotto logo): **2,873**
- 07-14-21-28-35-42 (multiples of 7): **2,367** (~**3,800x**)
- 01-02-03-04-05-06: **1,944** (~**3,100x**)
- 03-12-15-26-32-35 (roulette "jeu zéro"): 1,865
- 40-41-42-43-44-45: **1,230** (~**2,000x**). High numbers do not protect a ticket if they form a row.
- 01-11-21-31-33-41 and 01-11-21-31-41-45 (diagonals): 1,213 each; 05-10-15-20-25-30: 881; 06-12-18-24-30-36: 781.
- 0.9% of all entries were diagonal or vertical line patterns, vs 0.009% expected at random. Under random choice, the chance that *any* combination appeared more than 10 times would be 0.1%. — [Wang et al. 2016](https://doi.org/10.1017/S1930297500003089)

**Other countries**
- Canada 6/49: 7 picked ~50% more often than average; unpopular numbers (32, 29, 10, 30, 40, 39, 48, 12, 42, 41, 38, 18) were 15–30% less popular. — [Ziemba 2020](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf) **[S]** for ZBGS
- Maryland: 1-2-3-4-5-6 >2000x average in 6/40, and triples (333 at 9.93x) in Pick-3. — [Ziemba 2020](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf) **[S]** for Clotfelter & Cook
- UK 6/49: "About **10,000** people at one stage picked 1 to 6". The most popular single choice was reportedly **{7,14,21,28,35,42}**. Birth-date choices make 1–31 over-selected. Pattern-markers on the slip avoid vertical adjacency and the outer columns. Consecutive pairs bring 25% fewer jackpot winners than expected, consecutive triples about 35% fewer (88 vs 135), and 3+ numbers above 40 fewer than half. — [Haigh, Plus](https://plus.maths.org/content/comment/3243) **[P]**
- UK: 7 was chosen about 25% more often than 46, the least popular number. — [Southampton press release](https://web-archive.southampton.ac.uk/www.hpcc.ecs.soton.ac.uk/lottery/201.html) **[S]** (search snippet only; page returned 403)
- Switzerland (Riedwyl): about 2 players per combination on average, with past winners, neighbouring-country winners, lines and zig-zags far above that. — [Haigh, Plus](https://plus.maths.org/content/comment/3243) **[S]**
- Germany (Henze 1997): popular tickets are past winning numbers and slip patterns. — [IDEAS abstract](https://ideas.repec.org/a/bla/stanee/v51y1997i2p155-163.html) **[A]**

**Famous shared-jackpot events**
- **UK, 14 Jan 1995** (draw 9): numbers 7-17-23-32-38-42 (bonus 48). **133 jackpot winners**, each getting **£122,510** from a **£16,293,830** pool. This is still the UK record. — [lottery.co.uk results](https://www.lottery.co.uk/lotto/results-14-01-1995); [Haigh, Plus](https://plus.maths.org/content/comment/3243) (he also cites {2,12,19,28,38,48} with 57 winners); [THE: "baffled a Sussex mathematician"](https://www.timeshighereducation.com/node/5763) **[S]**
- **Philippines, Grand Lotto 6/55, 1 Oct 2022**: **9-18-27-36-45-54** (all multiples of 9). **433 winners** shared **₱236,091,188.40**, about **₱545,245 each** before 20% tax. Lawmakers called for a probe. — [Manila Bulletin](https://mb.com.ph/2022/10/02/433-bettors-hit-grand-lotto-jackpot-prize); [ABS-CBN](https://news.abs-cbn.com/news/10/01/22/433-winners-to-split-p236m-655-grand-lotto-jackpot); [Inquirer](https://newsinfo.inquirer.net/1673915/what-are-the-odds-433-bettors-win-over-₱236m-grand-lotto-prize) **[S]** (press)
- **South Africa PowerBall, 1 Dec 2020**: **5-6-7-8-9 + PowerBall 10**. **20 winners** shared about **R114M** (~**R5.7M each**; one outlet says R119M). Operator Ithuba said many players play such sequences, and the National Lotteries Commission investigated. — [TimesLive](https://www.timeslive.co.za/news/south-africa/2020-12-02-20-people-share-its-not-unusual-r114m-powerball-jackpot/); [TimesLive follow-up](https://www.timeslive.co.za/news/south-africa/2020-12-30-police-officer-among-winners-in-that-powerball-draw/); [The Citizen](https://citizen.co.za/news/south-africa/many-players-play-these-sequences-says-national-lottery-amid-social-media-uproar/amp) **[S]**
- **US Powerball, 30 Mar 2005**: **110 second-prize winners**, most playing numbers printed in fortune cookies from one New York maker. 89 were paid $100,000 and 21 with Power Play $500,000. This was a fixed-prize tier, so the lottery bore the cost rather than the winners. Outlets disagree on the cookie's sixth number. — [NBC News](https://www.nbcnews.com/news/amp/wbna7818686); [HeraldNet](https://www.heraldnet.com/news/cookies-fortunes-pay-off-for-lucky-110); [Snopes](https://www.snopes.com/luck/cookie.asp) **[S]**
- Clotfelter & Cook's Maryland counterfactual: had 1-2-3-4-5-6 been drawn, each jackpot winner would have got **$193.50**. — [Ziemba 2020](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf)

### Inferences
- The 433-winner Philippine event fits the Dutch finding that **arithmetic/vertical-column sets** (01-10-19-28-37-45, 09-18-27-36-44-45 and similar, differences of 9) are among the most-played. Whether 9-18-27-36-45-54 forms a column on the PCSO 6/55 slip was not verified.
- "Consecutive numbers are over-played" is a **myth with a twist**. *Full* runs (1–6, 5–10, 40–45) are heavily over-played. *Incidental* consecutive pairs or triples inside an otherwise random-looking ticket are **under-played** (UK: 25–35% fewer jackpot winners). A ticket with one or two adjacent pairs plus high numbers is a good "anti-crowd" shape.
- In a pool where 31 of 35 numbers are possible birthdays (Loto 5 z 35), the "go above 31" lever is much weaker than in 6/49 or 6/59. Pattern avoidance becomes the main lever (see Q7).

### Gaps
- No primary data on the number of combinations chosen per draw for Slovak games. Popularity must be inferred from published winner counts per tier (as Cox et al. did, and as this repo's `extra-vyplata` analysis attempts).
- The THE and Southampton pages could not be fetched, so details there are search-snippet level.

---

## Q3. How large is the expected-value gain from unpopular numbers, and can it make a game +EV alone?

### Takeaway
Typical documented gains are **+15–30% per strongly unpopular number** (Canadian 6/49) and **about 2x total expected winnings** for a well-chosen combination (UK, maximum-entropy). The more optimistic **1.5–2.25x return per $1** for 6/49 comes from a multiplicative number-level model. With payout rates of about 45–60%, a 2x multiplier can *in theory* push EV above 1. In practice the realised gain is smaller, the edge sits mostly in rare high tiers, and the variance is extreme. Published +EV opportunities come instead from **structural** features: carryovers, buying the pot, promotions.

### Cited Findings
- 6/49 model: "expected returns of $1.50 without carryover and up to $2.25 with carryover per dollar bet are possible", based on 0.45·F1…F6. — [Ziemba 2020, p. 35 and fn. 10](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf) **[S]** for ZBGS
- Even with an 18.1% edge, Kelly-optimal stakes are minuscule (0.00000011 of wealth) and "millions of years of wagering are required on average to have high confidence of winning". — [Ziemba 2020, pp. 35–36](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf) (MacLean, Ziemba & Blazenko 1992)
- UK: unpopular combinations can double expected winnings, but this "is not enough to make a profit in the UK lottery at present". — [Cox et al. 1998 record](https://www.econbiz.de/Record/using-maximum-entropy-to-double-one-s-expected-winnings-in-the-uk-national-lottery-cox/10007348112); [press release](https://web-archive.southampton.ac.uk/www.hpcc.ecs.soton.ac.uk/lottery/201.html) **[A]/[S]**
- Massachusetts numbers game: positive-EV unpopular numbers existed on paper, but "subsequent experience proved disappointing". — [Chernoff 1981](https://doi.org/10.1007/BF03022976) **[A]**
- Structural +EV cases from the same survey:
  - **Buying the pot** needs "a large carryover so the expected value of a random ticket is positive and there are not many tickets sold". Lotto BC (5/40, **658,008** combinations, jackpot = 91% of the net pool) met this. Even in big games "it is typical that there are **20–40%** of the combinations not covered" by the crowd, and syndicate expected returns are "typically **10–25%**". Transaction costs are enormous because tickets must be bought one at a time. — [Ziemba 2020, pp. 36–38](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf) (Moffitt & Ziemba 2019)
  - **Launch promotion**: British Columbia's inaugural lottery gave 6 tickets for the price of 1, an expected return of $2.31 per $1, a **131% edge**. — [Ziemba 2020, fn. 6](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf)
- **[OWN] Pari-mutuel share formula.** Suppose you win a shared prize and the other winners are approximately Poisson with mean μ·f, where μ is the expected number of *other* winners for an average-popularity combination and f is your combination's relative popularity. Then E[your share] = (1−e^(−μf))/(μf). Payout relative to an average combination:

  | μ (others expected) | f=0.5 | f=0.7 | f=0.85 | f=1 | f=1.5 | f=3 | f=10 |
  |---|---|---|---|---|---|---|---|
  | 0.05 (typical big-game jackpot) | 1.012 | 1.007 | 1.004 | 1 | 0.988 | 0.952 | 0.807 |
  | 0.3 | 1.075 | 1.044 | 1.022 | 1 | 0.932 | 0.763 | 0.367 |
  | 1 | 1.245 | 1.138 | 1.066 | 1 | 0.819 | 0.501 | 0.158 |
  | 3 | 1.635 | 1.319 | 1.141 | 1 | 0.694 | 0.351 | 0.105 |
  | ≥10 (low tiers with many winners) | ~2.0 | ~1.43 | ~1.18 | 1 | 0.667 | 0.333 | 0.100 |

### Inferences
- **When popularity matters**: (a) in **lower pari-mutuel tiers** with many winners (μ ≫ 1), where payout scales about 1/f and a 15% less popular set of matching numbers gives about +18%; (b) in **jackpots of games with high coverage** (many tickets per combination, or a carryover-driven sales boom), where μ approaches or exceeds 1. For a typical jackpot with μ ≪ 1, choosing an *unpopular* ticket adds almost nothing (+1%). Avoiding a *hugely popular* ticket (f = 1,000–5,000x, such as 1–6, multiples of 7 or "Lost") still matters enormously, because then μ·f ≫ 1 even when μ is tiny. So the asymmetric rule is **"never play a pattern" (big protection) and "prefer mildly unpopular numbers" (small gain)**.
- No study I found demonstrates a sustained, realised profit from number choice alone in a lotto game. The documented +EV cases rely on carryovers, buying the pot or promotions.

### Gaps
- I did not find realised (out-of-sample) returns for an unpopular-number strategy over many draws for any lotto. Chernoff's "disappointing" follow-up is the only realised evidence, and it is abstract-level.
- No published effect size exists for Slovak games.

---

## Q4. Random "quick pick" versus self-chosen numbers

### Takeaway
A true quick pick is a uniform random draw, so its expected co-winner count is exactly **average**. It cannot be a popular pattern (good), but it cannot target unpopular regions either (neutral). Self-pickers cluster heavily, so a *thoughtful* self-pick (random, then filtered away from birthdays and patterns) beats a quick pick in pari-mutuel tiers, while a *typical* self-pick does worse. The win probability is the same either way. Reliable official data on quick-pick shares are scarce.

### Cited Findings
- Dutch Lotto online: "By default, the computer system generates a random combination for each bet". The authors attribute weaker pattern effects among frequent players to their greater use of the random generator, and note people "tend to stick with defaults". — [Wang et al. 2016](https://doi.org/10.1017/S1930297500003089) **[P]**
- Riedwyl's advice is to start from a random selection and then filter (sum ≥ 177, 3–5 edge numbers, no clusters). — [Haigh, Plus](https://plus.maths.org/content/comment/3243) **[S]**
- "Over 70% of all Powerball tickets are quick picks". Of 39 Powerball jackpots in 2009–2016, 27 (~69%) went to quick picks, matching their sales share. — [The Donut Whole (blog)](https://www.thedonutwhole.com/how-many-people-won-the-powerball-with-a-quick-pick/) **[S, low reliability]**; similar commentary from a commercial site: [DrawAnalytics](https://www.drawanalytics.com/blog/quick-pick-vs-choosing-own-lottery-numbers) **[S]**

### Inferences
- Quick picks are generated independently per terminal and draw, so duplicates among quick-pick buyers occur at the uniform rate. They neither avoid nor seek popular combinations. In pari-mutuel tiers a quick pick is the **zero-edge baseline**, and the gain comes from moving away from where self-pickers cluster.
- If a game's quick-pick share is high (e.g., ~70%), the popularity skew of the *whole* ticket pool is diluted, so unpopular-number gains shrink. Cox et al. and Ziemba measured pools with substantial self-selection.

### Gaps
- No official TIPOS figure for the share of "náhodný tip" (random-tip) tickets was found. No peer-reviewed source gives quick-pick shares for any major lottery.
- I found no evidence on whether any lottery's quick-pick generator is non-uniform (e.g., excludes past winning combinations).

---

## Q5. Wheeling and coverage designs: when overlapping tickets help P(any prize)

### Takeaway
No ticket arrangement changes the **expected number of winning tickets** or the EV per ticket. Arrangement only reshapes the *distribution*. To **maximise P(at least one prize)** with k tickets, make them **disjoint** (no shared numbers). Classic "wheels" built around a shared core *lower* P(any prize) and instead bunch wins together. Guarantee designs (lotto designs L(n,k,p,t)) are mathematically elegant but expensive. The UK proof needs **27 tickets** to guarantee any prize (a 2-match, i.e. a free play) in 6/59, and the buyers still lost money.

### Cited Findings
- **Cushing & Stewart (2023/2024)**, arXiv [2307.12430](https://arxiv.org/abs/2307.12430), v3 retitled "Applying constraint programming to minimal lottery designs", "to appear in *Constraints*" **[P: abstract + HTML]**. **27 tickets** guarantee matching ≥2 of 6 drawn balls in 6/59 whatever the draw (45,057,474 possible draws), and **26 cannot**. The paper computes **L(n,6,6,2) for all n ≤ 70**. Selected values: **n=35 → 9, n=45 → 15, n=49 → 19, n=59 → 27, n=70 → 35**. Upper bounds come from disjoint unions of covering designs (including a Fano-plane-based 7-ticket (14,6,2) block), and lower bounds from constraint programming. They correct earlier work by Bate & van Rees (1998, n ≤ 54), and Füredi, Székely & Zubor (1996) give the general lower bound. The authors bought the 27 tickets for the 1 Jul 2023 draw, matched 2 balls on three tickets, and lost about £54 overall, concluding "one should expect to lose money when gambling". — [arXiv HTML v3](https://arxiv.org/html/2307.12430v3); [Manchester press release](https://www.manchester.ac.uk/discover/news/how-many-lottery-tickets-do-you-need-to-buy-to-guarantee-a-win-manchesters-mathematicians-find-the-answer/)
- Press coverage: the 27 tickets cost about £54, and a Sheffield Hallam mathematician found that "in 99% of cases" buyers still would not get their money back. — [Yahoo News](https://news.yahoo.com/british-mathematicians-theyve-figured-guarantee-135101516.html) **[S]**
- **[OWN] Exact and simulated P(any prize) by ticket structure.** Disjoint sets use the exact multivariate-hypergeometric count. Random sets use 200,000 Monte Carlo draws with fresh independent tickets. "Core overlap" means all tickets share t−1 numbers and differ in one.

  | Game / prize threshold | k | disjoint | independent random | shared core (wheel-like) | E[#winning tickets] |
  |---|---|---|---|---|---|
  | 6/49, ≥3 matches (1 ticket: 1.864%) | 4 | 7.44% | 7.24% | 4.14% | 0.0746 |
  | | 7 | 12.99% | 12.37% | 5.94% | 0.1305 |
  | 5/35, ≥2 matches (1 ticket: 13.89%) | 4 | **50.6%** | 45.0% | 26.1% | 0.556 |
  | | 7 (all 35 numbers) | **79.8%** | 65.0% | 34.6% | 0.973 |
  | 5/35, ≥3 matches (1 ticket: 1.386%) | 4 | 5.55% | 5.43% | 3.46% | 0.0555 |
  | | 7 | 9.71% | 9.29% | 5.15% | 0.0971 |

- **[PROJ] Extra výplata (6 z 27, prize from 3 main matches)**: one ticket gives P = 10.09%. Exhaustively optimised sets vs random sets of the same cost: **2 tickets 20.05% vs 19.18%, 4 tickets 39.56% vs 34.79%, 6 tickets 53.57% vs 47.40%**, and 8 tickets **~67% vs ~57%**. The optimiser's sets are nearly disjoint. — `/home/user/Mobil/extra-vyplata/data/results.json` (key `coverage`); `/home/user/Mobil/extra-vyplata/README.md`

### Inferences
- **Rule**: overlap between tickets can only redistribute probability. It never adds expected prizes. Disjoint tickets maximise P(any prize). Overlapping "wheels" increase P(several tickets win at once) and conditional multi-tier hits, which is pointless for EV and harmful for P(any).
- The gain from disjointness is **large when the lowest prize is "easy"** (5/35 with a 2-match prize: 50.6% vs 45.0% at 4 tickets; Extra výplata 6/27: +4.8 pp at 4 tickets). It is **negligible when the lowest prize is rare** (6/49 with 3 matches: 7.44% vs 7.24%).
- Guarantee designs (L(n,k,p,t)) only "guarantee" the cheapest tier. For n=35 with 6-number tickets, 9 tickets guarantee a 2-match. Loto 5 z 35 uses 5-number tickets with 5 drawn, so that value does **not** transfer directly.
- Disjointness and unpopularity are compatible. Choose k disjoint tickets, each built from mostly unpopular numbers and with no slip pattern.

### Gaps
- L(35,5,5,2) and L(35,5,5,3) (the exact guarantee sizes for Loto 5 z 35) and the equivalent for Extra výplata 6/27 were not found in the sources consulted. The Gordon covering repository (dmgordon.org/cover) and lottodesigns.altervista.org are named by Cushing & Stewart as tables.
- The TIPOS lowest-tier thresholds and whether those tiers are fixed or pari-mutuel need confirmation from the official rules, which other researchers cover.

---

## Q6. Psychology and biases: the "myths"

### Takeaway
"Hot", "cold", "due" and "overdue" numbers have no predictive value, because draws are independent. The documented biases matter only because they make **other players'** choices predictable, which an anti-crowd player can exploit in pari-mutuel tiers.

### Cited Findings
- **Gambler's fallacy**: Clotfelter & Cook (1993, *Management Science*, "The 'gambler's fallacy' in lottery play") document that the public chooses numbers less often immediately after they are drawn. Ziemba saw TV test draws in Canadian 6/49 influence purchases. — [Ziemba 2020, p. 34](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf) **[S]**
- **Gambler's fallacy vs hot hand by player type**: frequent Dutch players avoid recent winners and infrequent players chase them. This is consistent with Suetens, Galbo-Jørgensen & Tyran's Danish natural experiment, cited in the paper. — [Wang et al. 2016](https://doi.org/10.1017/S1930297500003089) **[P]**
- **Illusion of control**: in Langer's experiment, people who chose their own ticket demanded on average **$8.67** to sell it vs **$1.96** for assigned tickets, though the odds were identical. — [Ziemba 2020, p. 33](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf) **[S]**
- **"Due" numbers**: UK newspapers labelled numbers "due" or "hot", and Haigh notes there was no basis for this since draws are independent. — [Haigh, Plus](https://plus.maths.org/content/comment/3243)
- **Aesthetics and "looks random"**: players spread numbers evenly and avoid clusters, preferring patterns and "pleasing" combinations, "despite the fact that the parimutuel aspect … creates an incentive to strategically attempt to select unique combinations". — [Wang et al. 2016](https://doi.org/10.1017/S1930297500003089)
- **Ball bias** is a separate, mechanical question. Johnson & Klotz (1993) suggested small numbers were drawn more often in Lotto America (200 draws), while ZBGS found equal chances in Canadian 6/49. — [Ziemba 2020, fn. 8](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf) **[S]**
- **[PROJ]** The repository's own backtests found no formula (hot, cold, overdue, repeat-last) beating random on TIPOS draws. For example, Loto 5 z 35 over 1,008 draws: all z-scores within about ±1.6, χ² p = 0.18. — `/home/user/Mobil/tipos-all/data/multi.json`; `/home/user/Mobil/tipos-all/README.md`

### Inferences
- The **near-miss** effect (feeling "close" after matching 4 of 6) is frequently discussed in gambling psychology, but I did not source a lottery-specific study in this pass. Treat it as a motivational bias with no bearing on EV.
- Because frequent players avoid last draw's numbers, **repeating last draw's numbers** is a mild anti-crowd choice among frequent players. Infrequent players chase them, though, and full repeats of last week's winning combination are a known popular ticket (Riedwyl). The net effect is ambiguous, so do not replay the *whole* previous winning combination.

### Gaps
- No lottery-specific near-miss study was retrieved. Terrell (1994, NJ Pick-3) and Suetens et al. (2016, Denmark) were seen only as citations inside Wang et al.

---

## Q7. Application to TIPOS games and practical rules for a small-budget player

### Takeaway
For TIPOS, number choice can only (1) avoid sharing in the **pari-mutuel** tiers (Extra výplata 3–5 matches plus jackpot pools, Loto 5 z 35 shared tiers, the VAN 100,000 € top prize) and (2) via disjoint tickets, raise P(any prize). Neither turns a ~58% payout game into a +EV game on its own. Any +EV must come from structural features such as jackpot size vs sales, caps or promotions.

### Cited Findings
- **[PROJ] Extra výplata 6 z 27 + 1 z 7**, 1.50 € per field: payout ratio **57.9%**, average return about **0.87 € per 1.50 €** field (README) or 0.94 by another metric in `results.json`. One field gives P(any prize) = **10.09%**. Over 165 draws (Mar 2024–Nov 2026), **18 top-tier winners vs 12.0 expected** and **88 second-tier vs 72.2 expected** under uniform play, about 24.9M tickets estimated (≈151,000 per draw). — `/home/user/Mobil/extra-vyplata/data/results.json` (`economics`, `p_any_prize_1ticket`); `/home/user/Mobil/extra-vyplata/README.md`
- **[OWN]** Combination counts: Extra výplata main C(27,6) = **296,010** (×7 = 2,072,070 with the extra number); Loto 5 z 35 C(35,5) = **324,632**; VAN C(22,11) = **705,432**; for comparison 6/49 C(49,6) = 13,983,816. At ~151,000 tickets per draw, Extra výplata has μ ≈ **0.51 tickets per main 6-number combination** and ≈ 0.073 per full combination.
- Pari-mutuel gains are largest in tiers with many winners (payout ∝ 1/popularity) and for the jackpot when coverage μ is near or above 1 (see the Q3 table).

### Inferences
**Mapping to TIPOS games (all inference)**
- **Extra výplata (6/27)**: coverage is very high (μ ≈ 0.5 per main combination), so the **jackpot/top tier is exposed to sharing** far more than in 6/49 games, and the 3–5-match tiers have thousands of winners each draw. Popularity therefore matters in *every* pari-mutuel tier here. Expect roughly +10–20% per tier hit for a clearly unpopular, pattern-free ticket vs average, and losses of 30–90% when hitting with a patterned ticket (f = 1.5–10).
  - Caveat: in a 27-number pool **every** number (1–27) is a possible day of the month, so the "go above 31" lever does not exist. Popularity differences come mainly from 7 and other lucky numbers, small numbers (1–12 = months), slip patterns, multiples and past winners.
  - The repo's estimated per-number popularity range is only about −5% to +3.5%, but those estimates are **[PROJ]** and unaudited.
- **Loto 5 z 35**: 31 of 35 numbers are possible birthdays, so only **32–35** are "non-birthday". Months 1–12 and 7 remain over-played. The main levers are avoiding slip lines, columns, diagonals and multiples, avoiding 1-2-3-4-5, avoiding the previous winning set, and including some of 32–35 and some 13–31 numbers. If the lowest prize is a 2-match, **disjoint tickets** raise P(any prize) materially (4 tickets: 50.6% vs 45.0% random; 7 tickets covering all 35 numbers: 79.8% vs 65.0%).
- **Všetko alebo nič (11/22)**: only the 100,000 € top prize is shared. All lower prizes are fixed, so popularity is irrelevant there. For the top prize, avoid obviously structured 11-sets (1–11, 12–22, all odd, all even, slip rows or blocks, the previous draw). If the rules also pay the top prize for 0 matches, as the name suggests, a ticket's popularity also includes its complement's (e.g., 1–11 shares with 12–22). This rule was **not verified here**.

**Practical rules for a small-budget player** (rules 1–7 summarise the cited findings; numbers come from the sources above)
1. Number choice **never** changes the probability of winning; only payout-per-win in shared tiers. — [Ziemba 2020](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf)
2. **Never play patterns**: full sequences, rows, columns, diagonals, multiples (7-14-21…, 5-10-15…), corner/centre shapes, famous sets, last draw's combination, other lotteries' recent winners. These run 1,000–5,000x average popularity and caused the 133-, 433- and 20-way jackpot splits. — [Wang et al. 2016](https://doi.org/10.1017/S1930297500003089); press sources in Q2
3. **Lean on unpopular numbers**: higher numbers (above 31 where the pool allows), and numbers ending in 0, 8 or 9 (Canadian evidence). Avoid 7, 3, 5, 11 and 1–12. Avoid centre-of-slip clusters and prefer edge numbers. — [Ziemba 2020](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf); [Wang et al. 2016](https://doi.org/10.1017/S1930297500003089); [Haigh, Plus](https://plus.maths.org/content/comment/3243)
4. **Allow one incidental consecutive pair** inside an otherwise irregular ticket. UK draws with consecutive pairs had about 25% fewer jackpot winners. — [Haigh, Plus](https://plus.maths.org/content/comment/3243)
5. **Method**: generate random, then filter (Riedwyl-style). That beats both typical self-picks and plain quick picks in shared tiers. — [Haigh, Plus](https://plus.maths.org/content/comment/3243)
6. **Several tickets**: make them **disjoint** to maximise P(any prize). Do not buy overlapping "wheels" or guarantee systems expecting EV gains, since EV is unchanged and guarantees cover only the cheapest tier. — [Cushing & Stewart](https://arxiv.org/abs/2307.12430); [OWN] table in Q5
7. **Expectation management**: the best documented gain is about 2x expected winnings (UK) and a theoretical 1.5–2.25x in a 6/49 model. Realised gains are smaller, and the Kelly-optimal stake is essentially zero. Treat anti-popularity as **loss reduction**, not a profit system, unless a structural +EV condition (big carryover vs sales, promotion) is present. — [Ziemba 2020](https://www.fmg.ac.uk/sites/default/files/2020-09/dp-103.pdf); [Cox et al.](https://www.econbiz.de/Record/using-maximum-entropy-to-double-one-s-expected-winnings-in-the-uk-national-lottery-cox/10007348112); [Chernoff](https://doi.org/10.1007/BF03022976)

### Gaps
- **Unverified here**: TIPOS official rule details (which tiers are pari-mutuel vs fixed in Loto 5 z 35; Extra výplata tier-pool percentages; VAN 0-match rule and the 100,000 € cap/sharing mechanics). The assignment's description was taken as given.
- No public TIPOS data on ticket-level number choices or the quick-pick share. Popularity can only be estimated indirectly from per-tier winner counts (Cox et al.'s method). The repo's popularity estimates exist but were not audited in this pass.
- The Extra výplata excess of top-tier winners (18 vs 12.0 expected) is consistent with clustering of player choices, but it is a small-count statistic. Its p-value and method were not checked.
