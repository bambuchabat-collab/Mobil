# Lottery vulnerabilities, fraud and physical/RNG bias: what has actually made draws predictable or exploitable

Scope: documented RNG flaws and insider fraud; instant/scratch-card pattern flaws; mechanical draw tampering; science/statistics of mechanical ball machines; operator controls/standards; conclusion on what is plausible vs impossible for a modern state lottery such as Slovak TIPOS (mechanical ball draws for Loto, Loto 5 z 35, Extra výplata, Všetko alebo nič, Euromilióny; Keno possibly RNG). TIPOS specifics were not researched here (another researcher covers them).

Research notes: 2026-11-30. Several primary pages (Wired, CBC archive, Ombudsman fact sheet, Sophos) were blocked or rate-limited. Where a claim rests on a secondary or summary source, that is stated.

---

## Q1. Eddie Tipton / Multi-State Lottery Association (MUSL) RNG fraud (2005–2017): mechanism, detection, convictions

### Takeaway
This is the best-documented case of a "predictable" modern lottery. It was not an outside prediction. The insider who wrote the RNG code, MUSL's information security director, planted conditional code in the software random number generator so that on a few specific dates it gave outcomes he could predict. It was caught through the claim process (an anonymous-trust claim and store CCTV of the ticket purchase), not through statistics on draw outputs. He confessed to rigging jackpots in five states and got 25 years.

### Cited Findings
- Eddie Raymond Tipton was MUSL's information security director. He confessed to rigging a random number generator used in several state lotteries. — [Wikipedia: Hot Lotto fraud scandal](https://en.wikipedia.org/wiki/Hot_Lotto_fraud_scandal), citing [Des Moines Register 2017](http://www.desmoinesregister.com/story/news/crime-and-courts/2017/06/29/tipton-pleads-guilty-iowa-lottery-rigging-scandal/438039001/)
- He had written and installed code for the software that picked random numbers for games sold by MUSL member lotteries. He admitted tampering with the RNGs so that co-conspirators could claim jackpots in Colorado, Oklahoma, Wisconsin and Kansas, alongside the Iowa case. — [CBS News: "Former lottery computer programmer admits he rigged jackpots"](https://www.cbsnews.com/news/eddie-tipton-lottery-fraud-admits-he-rigged-jackpots); [NBC News](https://www.nbcnews.com/news/us-news/programmer-pleads-guilty-theft-lottery-rigging-scandal-n771251)
- **Mechanism (as reported from the Iowa DCI forensic work):**
  - Investigators found code that made the RNG stop producing random numbers on three particular days of the year when two other conditions were also met: specific days of the week and draws after a certain time of day. — [Kaspersky blog, 2016](https://www.kaspersky.com/blog/hacking-lottery/12685); [Sophos Naked Security, 2016](https://news.sophos.com/en-us/2016/04/08/forensics-uncover-how-brothers-rigged-the-lottery/) (search-snippet level; the page now redirects)
  - The malicious component was reportedly a .dll put in place after the daily security audit, and it deleted itself after running. — [Kaspersky blog](https://www.kaspersky.com/blog/hacking-lottery/12685)
  - Prosecutors alleged that on 20 November 2010 Tipton entered the locked draw room, ostensibly to change the draw computer's clock for daylight saving time. They said he used a USB drive to install self-destructing rootkit-type code. Cameras that day were reportedly set to record only about one second per minute. — [Wikipedia](https://en.wikipedia.org/wiki/Hot_Lotto_fraud_scandal), citing [Ars Technica 2015](https://arstechnica.com/tech-policy/2015/04/prosecutors-suspect-man-hacked-lottery-computers-to-score-winning-ticket/)
  - Investigators obtained a working RNG from a 2007 Wisconsin draw. Re-running it with the clock set to the right moment reproduced "the very same 'winning numbers'". The DCI affidavit said the numbers could be predicted by anyone who knew the RNGs, the security procedures and the algorithm. — [Sophos via search summary](https://news.sophos.com/en-us/2016/04/08/forensics-uncover-how-brothers-rigged-the-lottery/); [Kaspersky](https://www.kaspersky.com/blog/hacking-lottery/12685)
- **Affected draws:**
  - Colorado, 23 Nov 2005: brother Tommy Tipton shared a $568,990 jackpot.
  - Wisconsin Megabucks, 29 Dec 2007: $783,257, paid to a company controlled by associate Robert Rhodes.
  - Iowa Hot Lotto, 29 Dec 2010: about $14.3M–$16.5M; sources differ. The prize was never paid.
  - Oklahoma Hot Lotto, 23 Nov 2011: $1.2M.
  - Kansas: admitted, no details.
  - All from [Wikipedia](https://en.wikipedia.org/wiki/Hot_Lotto_fraud_scandal) and the Des Moines Register articles it cites.
- **Detection:**
  - The 2010 Iowa ticket went unclaimed for almost a year. Then came an attempted claim through a Quebec lawyer and a Belize shell, "Hexham Investments Trust". Iowa rules bar anonymous claims, and the claim was withdrawn.
  - In October 2014 investigators released store CCTV of the purchase. Co-workers identified Tipton, and MUSL employees were barred from playing.
  - Source: [Wikipedia](https://en.wikipedia.org/wiki/Hot_Lotto_fraud_scandal); [Des Moines Register 2014](http://www.desmoinesregister.com/story/news/crime-and-courts/2014/10/09/investigators-iowa-lottery-ticket-video-investigation/16982635/)
- **Convictions:**
  - In July 2015 a jury convicted him on the Iowa counts; he was sentenced to 10 years. In 2017 the Iowa Supreme Court vacated or dismissed those counts on statute-of-limitations grounds.
  - In June 2017 he pleaded guilty in Wisconsin, Colorado and Iowa (ongoing criminal conduct) and was sentenced to 25 years in August 2017. He was paroled in July 2022.
  - Tommy Tipton pleaded guilty and served 75 days. Rhodes pleaded guilty and got 6 months of house arrest plus $409,000 restitution.
  - Sources: [Wikipedia](https://en.wikipedia.org/wiki/Hot_Lotto_fraud_scandal); [Colorado AG / CBI press release](https://cbi.colorado.gov/news-article/ag-coffman-announces-guilty-plea-of-man-who-stole-millions-in-multi-state-lottery); [The Register 2017](https://www.theregister.com/2017/08/23/florida_judge_gives_lottery_scammer_more_private_time/)
- A 2015 MUSL memo revealed in later litigation showed MUSL security officers lacked confidence in the RNG process and recommended suspending some games. — [Wikipedia](https://en.wikipedia.org/wiki/Hot_Lotto_fraud_scandal), citing [New Jersey Herald 2018](https://www.njherald.com/story/business/2018/08/01/memo-iowa-lottery-kept-selling/3782206007/)
- Reforms: MUSL adopted new draw equipment and software, updated draw-room protocols, new cameras and greater separation of duties (Iowa Lottery CEO, April 2015). Hot Lotto was retired in October 2017. — [Wikipedia](https://en.wikipedia.org/wiki/Hot_Lotto_fraud_scandal), citing the [Des Moines Register 2015](http://www.desmoinesregister.com/story/news/crime-and-courts/2015/04/13/hot-lotto-ticket-trial-delayed/25715155/) and [Iowa Lottery press release](http://www.ialottery.com/Pages/Pressroom2017/N08-03-17.aspx)

### Inferences
- The exploit needed (1) privileged authorship of the RNG code, (2) physical or logical access to the draw computer, and (3) a confederate to buy and claim. Outside players had no way to see it or use it. The draws looked statistically random, because only a handful of dates were affected.
- It was caught because winning money has to pass through a traceable claim process, not because anyone spotted bias. This is the main reason post-Tipton controls focus on separation of duties, code integrity, audit trails and staff play bans (see Q6).
- For TIPOS this is relevant only to RNG-drawn games (possibly Keno). Even there the threat is insider fraud against the operator, which gives an ordinary player no exploitable edge.

### Gaps
- I could not retrieve the DCI affidavit itself or the AP article describing the exact trigger dates and computer-name condition. The specific values (dates, weekday, time) are therefore not stated here.
- Whether the code narrowed outcomes to a small set (requiring several tickets) or fixed one outcome is not confirmed from a primary source.

---

## Q2. Other well-documented software RNG failures (Keno, casino/lottery PRNGs)

### Takeaway
The other well-documented software case is the 1994 Montreal Casino Keno win (Daniel Corriveau). The keno computer was reportedly restarted each day from the same seed, so the number sequence repeated. A related analog is the 2010s exploitation of slot-machine PRNGs by a St Petersburg group (not a lottery). Both are seeding/PRNG design flaws of the kind that modern standards explicitly prohibit.

### Cited Findings
- **Corriveau (April 1994):**
  - Daniel Corriveau won about CAD 600,000 at Montreal Casino keno by picking 19 of 20 numbers three times in a row.
  - His "chaos theory" explanation is not supported. The contemporaneous explanation (Snyder, Casino Player, 1994) is that the machine lacked the clock chip used to vary seeds, so it cycled through the same numbers from the same starting point every day.
  - He was paid after investigators found no collusion with staff.
  - Sources: [Las Vegas Advisor (Snyder)](https://www.lasvegasadvisor.com/blog/a-keno-system-that-works/); [Wikipedia: Montreal Casino](https://en.wikipedia.org/wiki/Montreal_Casino)
- **Slot-machine PRNG exploitation (analog, not lottery):**
  - A St Petersburg group bought slot machines sold off after Russia's gambling ban and reverse-engineered their PRNGs. Operatives then filmed about two dozen spins on a target machine to infer its state and time their plays.
  - Murat Bliev and associates were arrested in the US.
  - Aristocrat told Wired it could not identify defects in the targeted games.
  - Sources: [Schneier on Security, "Predicting a Slot Machine's PRNG" (2017), summarizing Wired](https://www.schneier.com/blog/archives/2017/02/predicting_a_sl.html); [NPR transcript](https://www.npr.org/transcripts/531269097)
- Ontario's regulator, AGCO, now requires software RNGs to be "unpredictable", show no detectable pattern or correlation with earlier output, prevent seeds from being determined, and pass frequency, runs and serial-correlation tests at 99% confidence. — [AGCO Guide §21.1](https://www.agco.ca/en/lottery-and-gaming/responsibilities-and-resources/guides/21-random-number-generator-rng)
- The WLA Security Control Standard (SCS) 2024 §L.8 requires:
  - independent pre-deployment testing that electronic draw systems are random, and a documented policy for after-deployment testing;
  - checks that PRNG "seeding, reseeding, and buffer management are correct";
  - checks that converting raw random numbers into draw results "does not introduce bias";
  - randomness tests such as Diehard, NIST SP 800-22 and chi-squared tests.
  - Source: [WLA-SCS:2024 Code of Practice (PDF)](https://world-lotteries.org/volumes/downloads/Download_Center/Security/WLA_SCS_2024/202503_EN_WLA-SCS-2024_Code-of-Practice.pdf)

### Inferences
- Every documented software RNG exploit I found came from either insider code tampering (Tipton) or a weak or repeated seed or exposed PRNG state (Corriveau, slots). None came from "pattern spotting" in a properly seeded, cryptographically sound generator.
- A certified, WLA/AGCO-style RNG keno (if TIPOS Keno uses one) is designed so that past outputs reveal nothing about future ones. Analysing past keno results therefore has no basis as a strategy.

### Gaps
- I found no well-documented lottery RNG failure in Argentina or Eastern Europe. "Daniel Corrente" in the brief appears to be the Montreal case above (Daniel Corriveau). I found no other reliable sources for other Canadian keno RNG incidents.
- The original 1994 news reports on Corriveau (e.g., Montreal Gazette, NYT) were not retrieved, so the account rests on Snyder and Wikipedia.

---

## Q3. Instant/scratch-card pattern flaws and retailer/insider fraud (Srivastava; Ontario scandal)

### Takeaway
Scratch cards are the one product where outsiders have shown that a statistical "prediction" works, because instant tickets are pre-printed and non-random by design. Mohan Srivastava's 2003 tic-tac-toe "singleton" method is the canonical case, and the game was pulled. The largest proven insider problem, however, was retailers stealing customers' winning tickets: the Ontario 2006–07 scandal, exposed statistically by Jeffrey Rosenthal.

### Cited Findings
- **Srivastava (Ontario, 2003; Wired, Jan/Feb 2011):**
  - He was a Toronto geological statistician. His reasoning: lotteries must control how many winning tickets exist, so the ticket layout cannot be truly random.
  - The game had eight visible tic-tac-toe boards (72 exposed numbers from 1–39). A "singleton" is a number appearing only once on the visible boards. Three singletons in a row on one board predicted a winner with about 90% accuracy.
  - He alerted the Ontario Lottery and Gaming Corporation (OLG), which pulled the game "a day later".
  - He judged that exploiting it would earn less than his consulting work.
  - A variation "at least doubled his odds" on several other similar games.
  - A Gtech Printing executive told Wired that "breakability" is a main concern.
  - Sources: [Gizmodo summary of Wired](https://gizmodo.com/how-a-statistician-beat-scratch-lottery-tickets-5748942); [Wired article copy (page 1), Williams College](https://web.williams.edu/Mathematics/sjmiller/public_html/105Sp11/addcomments/Cracking%20the%20Scratch%20Lottery%20Code%20%20%20Magazine.htm)
  - Secondary sources differ on details: one says 4 million tickets with only 8 top prizes of $50,000, and that a Colorado version allowed about 70% prediction. — [Search summary incl. LotteryUSA](https://www.lotteryusa.com/news/how-one-man-cracked-code-scratch-off-games) (not verified against Wired)
- **Ontario retailer scandal (CBC Fifth Estate, 25 Oct 2006; Rosenthal analysis):**
  - From 1999 to 2006 there were 5,713 major ($50,000+) Ontario wins. About 200 (3.5%) went to lottery retailers or their staff.
  - The expected number was about 57. The chance of 200 or more by luck was "less than one chance in a trillion, trillion, trillion, trillion".
  - Even using OLG's most generous inputs, the expected number was 123, and 200 or more had odds of less than 1 in 7 billion.
  - Store owners alone won about 83, against at most about 26 expected.
  - Source: [Rosenthal, "Statistics and the Ontario Lottery Retailer Scandal" (CHANCE 2014; ref. version PDF)](https://linode.probability.ca/jeff/ftpdir/lotteryartref.pdf); [overview page](https://linode.probability.ca/lotteryscandal/)
- **Mechanism, the Bob Edmonds case:**
  - On 27 July 2001 a clerk checking Edmonds' tickets gave him a free ticket for one, kept the $250,000 winner and claimed it herself.
  - In March 2005 OLG paid him $200,000 under a confidentiality condition, then paid the remainder and apologised days before his death in April 2007.
  - Source: [Rosenthal PDF](https://linode.probability.ca/jeff/ftpdir/lotteryartref.pdf)
- **Consequences:**
  - The Ontario Ombudsman's report "A Game of Trust" (March 2007) found OLG too close to retailers and recommended independent regulation. The Alcohol and Gaming Commission of Ontario (AGCO) took over regulation, including review of all insider wins, and retailers must now register and follow a code of conduct. — [Ombudsman: A Game of Trust](https://ombudsman.on.ca/resources/reports,-cases-and-submissions/reports-on-investigations/2007/a-game-of-trust); [follow-up report PDF](https://www.ombudsman.on.ca/Files/sitemedia/Documents/Investigations/SORT%20Investigations/a-game-of-trust_olg_0809.pdf)
  - The Ombudsman fact sheet reports 31 major insider wins in fiscal 2005–06 (26 in retail). Average monthly lottery spending was $22.30 for retailers vs $12.20 for consumers. A later Deloitte review put insider wins at 3.4% of winnings, twice OLG's 1.7% estimate, totalling about $198M over 13 years. — [Ombudsman fact sheet](https://www.ombudsman.on.ca/sites/default/files/documents/GameofTrustFactsEN.pdf) (figures taken from search summary; the PDF returned 502 when fetched)
  - The OLG CEO was fired, and so was the BC Lottery Corporation president after a BC ombudsman probe. Nova Scotia store owners won 22 of 448 major ($25,000+) prizes from 2001–2006 vs about 1 expected. Western Canada retailers won 67 $10,000+ prizes from 2003–2006 vs at most 34 expected. — [Rosenthal PDF](https://linode.probability.ca/jeff/ftpdir/lotteryartref.pdf)
  - Criminal cases followed. Store owner Hafiz Malik cashed a customer group's $5.7M ticket and got one year in prison (2009); OLG paid the victims $6.5M. Overall the scandal led to "several criminal charges, jail time, and payouts totalling over twenty million dollars". — [Rosenthal PDF](https://linode.probability.ca/jeff/ftpdir/lotteryartref.pdf)
  - Reforms: ticket checkers visible to customers with audible win signals, customers sign tickets before redeeming, self-check machines, and retailers barred from buying at their own store. — [Rosenthal PDF](https://linode.probability.ca/jeff/ftpdir/lotteryartref.pdf)
  - Rosenthal reports that similar retailer-win patterns were later found in Florida, Boston, Atlanta, Indiana, Iowa, Vermont and Pennsylvania. — [Rosenthal overview](https://linode.probability.ca/lotteryscandal/)
- Italy: ANSA reported in 2020 that twelve current and former state lottery staff stole winning scratch cards. — [ANSA, 29 Oct 2020](https://ansa.it/english/news/general_news/2020/10/29/state-lottery-staff-stole-winning-scratch-cards_f3963106-389b-4da6-b697-d05e83f8d25e.html) (headline only; details not verified)

### Inferences
- Instant games are deterministic, pre-printed inventories, so layout flaws and "insider knowledge of where winners are" are real risks. Draw games (balls or certified RNG) don't have this property.
- For a player, the practical lessons are defensive: sign tickets, check results yourself or via the operator's app or self-checker, and never let a clerk "check" a ticket. These guard against the retailer fraud that actually happened. They are not a source of edge.
- A Srivastava-style flaw in a TIPOS instant game ("žreby") is conceivable in principle. But it would be a one-off design defect, needs bulk ticket access, and gets pulled once noticed. Modern printers treat "breakability" as a design requirement.

### Gaps
- I couldn't fetch the full Wired text (blocked), so the details of other games Srivastava cracked and the exact OLG response timeline rest on Gizmodo and secondary summaries.
- The CBC Fifth Estate archive pages were rate-limited, so I relied on Rosenthal's own write-up instead.

---

## Q4. Mechanical draw tampering (Pennsylvania 1980 "Triple Six Fix", Milan Lotto, others)

### Takeaway
Every documented compromise of a mechanical ball draw I found was physical tampering by insiders who could touch the balls: weighted balls in Pennsylvania in 1980, and marked/polished balls with coached child drawers in Milan from about 1982 to 1998. None involved outsiders predicting an untampered machine.

### Cited Findings
- **Pennsylvania Daily Number, 24 April 1980:**
  - Announcer Nick Perry and lottery official Edward Plevel arranged for latex paint to be injected into every ball except 4 and 6. The added weight let the balls lift off the bottom but kept them from reaching the suction tube.
  - A stagehand swapped the rigged set in. The draw came up 6-6-6.
  - Sources: [Wikipedia: 1980 Pennsylvania Lottery scandal](https://en.wikipedia.org/wiki/1980_Pennsylvania_Lottery_scandal); [The Hustle](https://thehustle.co/the-local-tv-star-who-rigged-the-lottery)
  - Per LotteryUSA:
    - The machines were left unsupervised for 15 minutes.
    - The conspirators bought 14,700 tickets, a potential $1.8M payout.
    - A bookmaker's tip to a reporter exposed it.
    - A grand jury found the lottery rigged on 19 Sept 1980, and Perry and Plevel were convicted on 11 May 1981.
    - The case prompted stricter security nationwide.
    - Source: [LotteryUSA: science of lottery machines](https://www.lotteryusa.com/news/science-lottery-machines-how-random-is-random)
  - Other sources give different ticket and payout figures (14,000 tickets; about $1.2M). — [LotteryUSA "how scammers rigged"](https://www.lotteryusa.com/news/how-scammers-rigged-pennsylvania-lottery)
- **Milan Lotto (Italy), exposed January 1999:**
  - Children drew five balls from a revolving basket of 80. Their blindfolds let them see enough to pick specially polished balls; a fixed draw typically had seven marked balls. The children were "tutored" and were often relatives or friends' children.
  - Nine people were arrested, including organiser Giuseppe Alberti (who worked at the Intendenza di Finanza), two lottery officials and a police officer. Investigators froze £5.2M.
  - Investigators believed some rigging went back to 1982. An anonymous letter in early 1998 triggered the investigation.
  - Source: [Irish Times, 20 Jan 1999](https://www.irishtimes.com/news/it-could-be-you-if-your-name-s-alberti-1.1256852)
  - LotteryUSA's more sensational account (e.g., drive-by shootings) is not corroborated and should be treated with caution. — [LotteryUSA](https://www.lotteryusa.com/news/wild-lottery-scam-1999-involved-blindfolded-kids)
- **Suspicious-looking draws are investigated and usually innocent:**
  - South Africa's Powerball of 1 Dec 2020 came up 5-6-7-8-9 + 10 with 20 jackpot winners. The operator (Ithuba) and the National Lotteries Commission investigated and reported no fraud. — [UPI](https://www.upi.com/odd_news/2020/12/03/s-african-lottery-drawing-comes-up-5-6-7-8-9-10/6331607014489); [GV Wire/ABC](https://gvwire.com/2020/12/03/20-people-won-south-african-lottery-after-playing-5-6-7-8-9-and-10-investigation-showed-no-fraud-report/?amp=1)

### Inferences
- Both proven mechanical frauds depended on (a) unsupervised physical access to balls or machines and (b) a manual draw procedure open to sleight of hand. Modern controls target exactly these: sealed and logged storage, random set and machine selection, weighing before and after, independent witnesses and CCTV (see Q6).
- The 1980 case is also a natural experiment showing that large weight differences (paint injected inside the ball) produce gross, controllable bias. That is why ball sets are weighed to tight tolerances (Texas: ±0.095 g for ping-pong-type balls). Tampering that crude would now be caught by routine weighing and statistical review.

### Gaps
- Italian court outcomes (sentences) for the Milan case were not retrieved.
- I found no reliable documentation of other mechanical-draw tampering cases. I did not verify the 2022 Philippines Grand Lotto "433 winners" draw.

---

## Q5. Science/statistics: can mechanical ball machines be biased or predicted?

### Takeaway
Published statistical analyses of national lotto draws (UK: Haigh 1997, Spiegelhalter; Genest–Lockhart–Stephens 2002; an arXiv auditing framework) find results consistent with randomness. I found no peer-reviewed lottery-specific physics paper showing a drum or air-mix machine can be predicted. The closest analogs are roulette and coin-toss mechanics. They show that prediction needs precise in-flight measurement of initial conditions, and that small physical imperfections produce only small biases. Both points cut against any exploitable edge in a sealed, multi-collision lottery machine with rotated, weighed ball sets.

### Cited Findings
- Haigh (1997, Journal of the Royal Statistical Society) tested the first 96 UK National Lottery draws. The data were consistent with random drawing for both individual number frequencies and waiting times between appearances. — [Search summary of Haigh, JRSS](https://zendy.io/title/10.1111/1467-985x.00056)
- Spiegelhalter's analyses used a chi-square test adjusted for drawing without replacement (multiply by about 48/43, factor about 1.12). All 24 statistics computed lay within the central 95% interval for χ²(48). A 72-draw gap for ball 17 over 1,240 draws was "almost exactly the average maximum gap" expected. — [Understanding Uncertainty: "Is the Lottery biased?"](https://understandinguncertainty.org/node/41); [Plus magazine](https://plus.maths.org/issue45/risk)
- Genest, Lockhart and Stephens (2002, The Statistician / JRSS D) set out chi-square tests of whether lottery numbers are equally likely singly, in pairs or in larger subsets, accounting for dependence from sampling without replacement. — [Genest, Lockhart & Stephens 2002 (PDF)](https://www.sfu.ca/~lockhart/Research/Papers/GenestLockhartStephensJRSSD02.pdf)
- An arXiv paper gives a statistical auditing and randomness test framework for lotto k/N games (hypergeometric model; applied to Mexican and Italian lotteries per search summary). — [arXiv 0806.4595](https://ar5iv.arxiv.org/html/0806.4595)
- **Roulette analog:** Small & Tse (Chaos, 2012) showed that a classical-mechanics model fed with measured initial ball/wheel position, velocity and deceleration could predict roulette well enough for a positive expected return. They also found that even a very slight table tilt causes a pronounced bias. The prediction depends on measuring the system in real time before bets close. — [arXiv 1204.6412, "Predicting the outcome of roulette"](https://arxiv.org/abs/1204.6412); [AIP Inside Science](https://www.aip.org/inside-science/physics-knowledge-can-tilt-the-odds-of-roulette)
- **Coin-toss analog:** Diaconis, Holmes & Montgomery (SIAM Review 2007) showed that physics introduces a small "dynamical bias" toward the starting face, roughly 0.8 percentage points (about 50.8%) for a typical tosser. A 2023 study of about 350,000 flips estimated 50.6–50.9%. Diaconis noted it would take about 10,000 tosses for a casual observer to notice. — [Diaconis et al. PDF](https://www.stat.berkeley.edu/~aldous/157/Papers/diaconis_coinbias.pdf); [arXiv 2310.04153](https://arxiv.org/html/2310.04153v4); [Aldous, Berkeley](https://www.stat.berkeley.edu/~aldous/Real-World/coin_tosses.html)
- **Machine types:**
  - Gravity-pick machines tumble balls with counter-rotating paddles and draw them by gravity or a rising shaft.
  - Air-mix machines churn lightweight ping-pong-type balls with air jets, and selected balls travel up tubes.
  - The manufacturer SmartPlay says randomness depends on ball sets with "very tight weight tolerance".
  - Source: [LotteryUSA: "The Science of Lottery Machines"](https://www.lotteryusa.com/news/science-lottery-machines-how-random-is-random)

### Inferences
- **Detectability is very low (my own arithmetic, not from a source).**
  - In a 5/35 game, each number appears with probability 5/35 ≈ 0.143 per draw.
  - Detecting a single ball that comes up 10% more often (0.157 instead of 0.143) at about 2 standard errors needs roughly 2,400 draws. That is about 23 years at two draws a week, before correcting for testing 35 balls at once.
  - A 2% relative bias needs about 60,000 draws. A 6/45 game is similar (about 2,600 draws for 10%).
  - Ball-set rotation and set replacement mean any set-specific bias is diluted and never stays fixed long enough to learn.
- **The payoff would be negligible.** Even a real 10% relative bias on one number raises a ticket's chance of containing that number by about 10%. That is tiny next to the roughly 50% of stakes typically retained by lotteries. Tolerances like Texas's ±0.095 g are meant to keep bias far below that level.
- **Ball-by-ball prediction is impractical.** By analogy with roulette, it would need real-time measurement of every ball's position and velocity inside a sealed, multi-collision chaotic mixer, with prediction finished before betting closes. Lottery betting closes before the draw starts, so no in-flight information is ever available to a bettor. That is a decisive difference from roulette, where bets can be placed after the spin begins.
- Long gaps, "hot" or "cold" numbers and repeated patterns fall within expected random variation, as the Spiegelhalter gap example shows. They don't indicate bias.

### Gaps
- I found no peer-reviewed physics or simulation study (e.g., discrete-element modelling) of lottery drum or air-mix ball dynamics, and no published operator report of a machine or ball set actually found biased in service. Operator statistical reviews (e.g., Texas's independent statistician) are generally not published.
- I could not access Haigh 1997 beyond the abstract-level summary.

---

## Q6. Standards and operator controls (WLA SCS, GLI, regulators, draw procedures)

### Takeaway
Modern controls target both proven attack paths. For physical draws: certified ball sets within tight weight and diameter tolerances (inspected by an independent authority, including radiography), sealed storage, random selection and rotation of machines and sets, weighing, independent witnesses and statistical review of results. For RNG draws: independent pre-deployment randomness certification, protection of seeds and code, separation of duties, and audit trails.

### Cited Findings
- **WLA SCS:2024 §L.2.3, physical drawing appliances and ball sets:**
  - Draw appliances and ball sets must be inspected on delivery and regularly "in consultation with an independent authority", against specifications "e.g., weight, diameter, bounce, radiography for the ball sets". Components with findings "should not be used".
  - Draw appliances must be inspected and maintained at least annually.
  - Ball sets must be compatible with the machine: documented nominal values, min/max diameter and weight, and allowable spreads.
  - Substitute appliances and ball sets must be available for live draws.
  - Handling, storage and movement must be secured, with authorised persons and checks before, during and after.
  - Source: [WLA-SCS:2024 Code of Practice](https://world-lotteries.org/volumes/downloads/Download_Center/Security/WLA_SCS_2024/202503_EN_WLA-SCS-2024_Code-of-Practice.pdf); [WLA SCS overview](https://world-lotteries.org/services/industry-standards/security-and-risk-management-2/security-standard-2024)
- **WLA SCS:2024, draw conduct:**
  - The draw policy names accredited external participants ("the security officer, the court bailiff/regulator representative").
  - L.2.1.7 requires working instructions to cover any rule requiring "independent observers to be present during a draw".
  - L.2.2.8 requires that no individual with access to the central gaming system can manipulate transactions before, during or after a draw, with a clear audit trail.
  - Source: [WLA-SCS:2024 Code of Practice](https://world-lotteries.org/volumes/downloads/Download_Center/Security/WLA_SCS_2024/202503_EN_WLA-SCS-2024_Code-of-Practice.pdf)
- **WLA SCS:2024 §L.8, RNG draws:**
  - Physical and logical protection of the RNG entropy source and the drawing algorithm, with network segregation, OS hardening and segregation of duties.
  - Authenticated, integrity-protected links between the RNG and the draw algorithm.
  - Independent pre-deployment randomness verification and post-deployment testing (Diehard, NIST SP 800-22, chi-squared).
  - Checks on PRNG seeding and reseeding, and on bias introduced when transforming raw output.
  - Source: [WLA-SCS:2024 Code of Practice](https://world-lotteries.org/volumes/downloads/Download_Center/Security/WLA_SCS_2024/202503_EN_WLA-SCS-2024_Code-of-Practice.pdf)
  - WLA SCS:2024 replaced WLA-SCS:2020 and is certified by external auditors. — [WLA SCS 2024 Guide to Certification](https://world-lotteries.org/volumes/downloads/Download_Center/Security/WLA_SCS_2024/WLA-SCS-2024_Guide-to-Certification_EN_202410.pdf); [SGS certification service page](https://www.sgs.com/en-zm/services/wla-scs-2020-lottery-certification)
- **AGCO (Ontario) §21.2, physical RNGs:** balls, wheels and dice must be "of equal size and mass" and "homogeneously distributed so that none is weighted toward a result". Each designator must identify its set, and designators must be replaced within their life cycle. — [AGCO Guide §21](https://www.agco.ca/en/lottery-and-gaming/responsibilities-and-resources/guides/21-random-number-generator-rng)
- **Texas Lottery procedures (example of US practice):**
  - Machines come from SmartPlay or Garron, and each game has multiple machines and ball sets.
  - Machines are rotated monthly. The ball set is designated using the previous day's results.
  - Ping-pong balls must be within 0.095 g of the set average, and natural-rubber balls within 1 g.
  - An independent accounting firm observes weighing and certifies draws.
  - An independent statistician reviews all ball weights, pre-test results and official results.
  - Draws are video-recorded, and storage and studio rooms are sealed with logged tamper-evident seals.
  - Source: [Texas Lottery: Drawing Procedures](https://www.texaslottery.com/export/sites/lottery/Games/drawing_procedures.html)
- **Other US examples:**
  - Florida rules require weighing of primary ball sets, a secondary set if the first is out of tolerance, and an independent CPA witness. — [Florida Administrative Code 53ER21-67](https://regulations.justia.com/states/florida/53/53/chapter-53er21/section-53er21-67/)
  - New York randomly selects among multiple ball sets and weighs balls before and after draws to detect tampering. — [LotteryUSA](https://www.lotteryusa.com/news/science-lottery-machines-how-random-is-random)
  - Virginia picks the ball set and machine at random two hours before the draw. — [Virginia Lottery: Drawing Security](https://www.valottery.com/aboutus/security)
- **Manufacturer quality assurance (vendor claims):** SmartPlay machines go through a 59-item quality checklist and 100 simulated games with the client's settings. Every ball set is checked with a "Digital Ball Validation System" (DBVS), third-party certification is used, and newer controllers add RFID tracking, passcodes and access logs. — [LotteryUSA](https://www.lotteryusa.com/news/science-lottery-machines-how-random-is-random); [SmartPlay on GLI-11 and certification](https://www.smartplay.com/news/navigating-gli-11-and-industry-certification-standards-for-draw-systems) (vendor marketing)
- **GLI standards:** GLI-11 is GLI's gaming-device standard and includes RNG requirements. GLI-15 covers electronic bingo and keno systems, and GLI-31 covers electronic raffle systems (including §4.2 RNG requirements). Regulators adopt these by reference, e.g., Maine. — [GLI-11 v1.3 (PDF)](https://gaminglabs.com/wp-content/uploads/2026/01/GLI-11-v1-3.pdf); [Maine rule appendix](https://www11.maine.gov/sos/cec/rules/16/633/633c030-appendix-A.pdf); [GLI-31](https://www.oag.ca.gov/sites/all/files/agweb/pdfs/gambling/gli-31-electronic-raffle-systems.pdf)
- **Post-Tipton MUSL reforms:** new draw equipment and software, draw-room protocols, cameras and separation of duties. — [Wikipedia, citing Des Moines Register](https://en.wikipedia.org/wiki/Hot_Lotto_fraud_scandal)

### Inferences
- Each historic attack is now explicitly covered:
  - weighted balls (1980) → weighing tolerances, radiography and before/after checks;
  - marked balls and coached drawers (Milan) → machine draws, CCTV and independent observers;
  - insider RNG code (Tipton) → independent RNG certification, code integrity, separation of duties and audit trails;
  - retailer ticket theft (Ontario) → customer-facing checkers, ticket signing, insider-win review.
- The residual risk is insider collusion that defeats several controls at once. That is a risk to the operator and the honest player pool, not an edge an outside player can capture.

### Gaps
- I did not retrieve the exact text of GLI-11's RNG clauses, or any GLI standard specific to physical lottery draw equipment. Vendor claims (SmartPlay) that GLI-11 covers mechanical draw equipment are unverified.
- ISO 27001's role (WLA SCS is built on top of ISO/IEC 27001) was not separately sourced in this session.
- I found no specific published certification documents for Ryo-Catteau (Venus/Pegasus) machines used in European draws.

---

## Q7. Is there any proven case of predicting a properly run mechanical draw? Overall conclusion for a modern state lottery (relevance to TIPOS)

### Takeaway
No. I found no documented, credible case of anyone predicting or gaining a statistical edge on a properly run (untampered, supervised) mechanical lottery draw. Every proven exploit falls into one of four groups:
- insider physical tampering (Pennsylvania 1980; Milan to 1998);
- insider software tampering (Tipton);
- a flawed PRNG seed or state in RNG games (Montreal keno 1994; slot PRNGs);
- design flaws or theft in instant tickets and retail (Srivastava; Ontario retailers).

### Cited Findings
- The documented mechanical frauds both needed insiders with physical access to balls. — [Wikipedia: 1980 PA scandal](https://en.wikipedia.org/wiki/1980_Pennsylvania_Lottery_scandal); [Irish Times 1999](https://www.irishtimes.com/news/it-could-be-you-if-your-name-s-alberti-1.1256852)
- Statistical tests of national lotto draws find results consistent with randomness. — [Understanding Uncertainty](https://understandinguncertainty.org/node/41); [Genest et al. 2002](https://www.sfu.ca/~lockhart/Research/Papers/GenestLockhartStephensJRSSD02.pdf)
- The only demonstrated physics-based prediction of a mechanical randomiser (roulette) needs in-flight measurement before bets close. — [Small & Tse 2012](https://arxiv.org/abs/1204.6412)
- Draws that look anomalous (5-6-7-8-9-10) are investigated and found legitimate. — [UPI 2020](https://www.upi.com/odd_news/2020/12/03/s-african-lottery-drawing-comes-up-5-6-7-8-9-10/6331607014489)

### Inferences (plausible vs impossible for TIPOS-type games)
- **Effectively impossible for a player:**
  - predicting mechanical Loto / Loto 5 z 35 / Extra výplata / Všetko alebo nič / Euromilióny numbers from past results, number frequencies, "hot/cold" numbers or physics;
  - exploiting a ball or machine bias.
  - Reasons:
    - Bets close before the draw, so no in-flight information is available.
    - Any bias small enough to pass weighing, radiography and chi-square review would take thousands of draws to detect.
    - Rotation of sets and machines means no fixed bias persists.
    - Even a detected bias would add a few percent at most against a roughly 50% house take.
- **Theoretically possible but not player-exploitable:**
  - Insider fraud by staff with access to balls, machines or RNG code, in the Tipton / Pennsylvania 1980 pattern. It is mitigated by WLA SCS-type controls (independent observers or bailiff, sealed storage, weighing, RNG certification, separation of duties), and an outsider couldn't detect or use it.
- **Plausible but rare: a design flaw in an instant ticket** (Srivastava-type). It would be a one-off, needs bulk buying to exploit, and the game is pulled once reported. It applies to instant tickets, not draw games.
- **Real risk to the player rather than an edge: retailer theft of winning tickets** (Ontario). Defences are to sign tickets and to check results personally or through the operator's own channels.
- **RNG-based Keno (if TIPOS Keno uses an RNG):**
  - Exploitation would need a defective or repeating seed (Montreal 1994) or insider code (Tipton). Standards since then (WLA SCS §L.8, AGCO §21.1, GLI) require unpredictable, protected seeds and independent certification.
  - Past keno results carry no usable information about future draws from a certified RNG.
- **Bottom line:** For a modern, WLA-certified state lottery, the only routes that have ever produced "predictable" or exploitable results need privileged insider access or a game-design defect. None gives an ordinary player a way to predict mechanical ball draws.

### Gaps
- I didn't verify whether TIPOS holds WLA SCS certification or what its draw procedures and Keno RNG are; that is out of scope and covered by another researcher.
- I didn't search for operator-published statistical reports for EuroMillions draws (held in Paris on Stresa machines).
- Game-design exploits that are legal but structural, such as Massachusetts Cash WinFall roll-downs or buying every combination (Texas Lotto 2023), were not researched here. They are a different category ("positive expected value from game rules", not prediction) and may be covered elsewhere.
