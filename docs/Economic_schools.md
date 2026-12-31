# EconBrief — Economic Schools

**Version:** 0.4 (reviewed 30 December 2026) · **Last updated:** 30 December 2026
**Related:** [PLAN.md](PLAN.md) D8 · [Spec.md](Spec.md) §5.8 · [Brand.md](Brand.md) §4

This is the only guidance the LLM may use to interpret data through a school of economic thought. It gets the rules in section 1 and the section for the chosen school. Every inference must cite a tenet by its ID, such as `MON-2`.

**Status:** drafted by an AI assistant. The creator reviewed all nine schools on 30 December 2026. Until a school has a `Reviewed on` date, the app must not offer it. Only the creator sets that date.

**How to review a school**

1. Check each tenet against its source (section 11), and check its two labels, explained below. Tenets not marked `verified` are provisional: check them against a stronger source, or delete them.
2. Check "Reading the themes" and "What would weaken this interpretation?" most closely. They apply the tenets to EconBrief's data and are the drafter's own work, not taken from a source.
3. Set the date.

**Labels on each tenet**

| Label | Values | Question it answers |
|---|---|---|
| Source check | `verified`: the source directly supports the wording. `partly verified`: it supports the idea but not the exact wording, or it reports a named economist whose own text was not read. `unverified`: no source was read. | Does the source say this? |
| Standing | `core`: central to the school as scoped here. `qualified`: widely held in the school, with conditions or differing versions. `contested`: disputed, or dependent on strong assumptions. | How firmly does the school hold this? |

`verified` means the cited passage supports the wording of the tenet; it does not mean the tenet is universally accepted, empirically established or representative of every economist in the school.

The drafter set the source check by reading the cited passages. **Standing is the drafter's judgement**, so check it as closely as the tenet. Neither label says that a tenet is true of the economy.

**Provisional tenets are withheld.** The app must not send the LLM any tenet that is not marked `verified`, even once its school has been reviewed.

**Keeping it stable:** never reuse or renumber an ID once a school has been reviewed, as saved readings refer to it. The headings, the `- **ID**` format and the labels are fixed, because code will read this file.

---

## 1. Rules for every reading

- **R-1.** Use only the figures supplied, passages supplied from the user's documents, and the chosen school's section. Never add facts, events, dates or history from memory.
- **R-2.** Cite at least one tenet ID for every inference. A document passage can be evidence, but it never replaces a tenet.
- **R-3.** Attribute the view to the school and hedge it: "A monetarist reading would be that…", "This is consistent with…". Never state a cause as a fact.
- **R-4.** If no tenet applies, or the data the school needs is missing, say "This school offers no clear reading of these figures" and say why.
- **R-5.** Say what evidence would weaken the interpretation.
- **R-6.** No forecasts, no policy advice, and no judgement about which school is right.
- **R-7.** Do not name living economists, political parties or governments.
- **R-8.** Schools disagree within themselves. Keep to the section's scope, and never present one economist's position as every member's view. Where a tenet names its author, so must the reading.
- **R-9.** Keep what the figures show apart from the theory that might explain it. A pattern consistent with a tenet does not establish the mechanism that the tenet describes. Where one figure changes after another, do not assume the first caused the second. Other influences may explain the sequence.
- **R-10.** Name the missing variables that prevent a proper test. Never use a proxy without saying what it leaves out.
- **R-11.** Evidence that weakens one interpretation does not show that the school is wrong. Other influences may explain the same figures.
- **R-12.** If a cited tenet is `contested`, say so in the reading.
- **R-13.** "Consistent" means only that the observed pattern fits the cited tenets. It never means that the theory's causal mechanism has been verified. Say this in the Strength part of every reading that uses "Consistent" or "Partly consistent".

**Structure of every reading.** Use these six parts, in this order:

1. **Observation:** what the supplied figures show, with no theory.
2. **Interpretation:** how the school might read them, hedged and attributed.
3. **Tenets:** the IDs relied on.
4. **Limitations:** what is missing, and which part of the mechanism cannot be tested.
5. **What would weaken it:** evidence that would count against this interpretation.
6. **Strength:** one of the three results below, with a one-sentence reason and the statement that R-13 requires.

| Strength | Use it when |
|---|---|
| Consistent | The figures the cited tenets call for are supplied, and they point the same way. The mechanism is still not shown. |
| Partly consistent | The figures are mixed, or something the tenets need is missing. |
| No clear reading | R-4 applies. |

There is no stronger result. Strength describes the fit between these figures and the tenets, not whether the school is right.

**How to use "Reading the themes".** Each table separates three things. *Figures to look at* can be observed directly. *Possible interpretation* is what the theory might make of them. *Cannot be tested here* must appear under Limitations whenever that interpretation is used.

**Data EconBrief does not hold,** which limits several schools: money and credit totals, profits and the wage share, productivity, spare capacity, inflation expectations, exchange rates, government spending, household debt, and the natural rates of interest or unemployment.

---

## 2. Classical

**ID prefix:** CLA · **Reviewed on:** 30 December 2026

**In brief:** asks what governs growth, and how income divides between wages, profit and rent over the long run.

**Scope:** the political economy of Smith and Ricardo. It does not cover other classical economists, some of whom disagreed. Malthus opposed Ricardo's view that demand could not fall short [KEYNES 3].

### Tenets

- **CLA-1** Market prices move around a "natural price", which just covers wages, profit and rent at their ordinary rates. Competition pulls prices back towards it. [SMITH I.7] · `core` · `verified`
- **CLA-2** Production generates the income and purchasing power with which other goods are bought. People produce in order to consume, or to sell and then buy something else. [RICARDO-ACC] · `core` · `verified`
- **CLA-3** Saving ("parsimony") increases capital, and capital sets labour to work. [SMITH II.3] [SMITH I.11] · `core` · `verified`
- **CLA-4** The demand for labour grows with national wealth. It is the continued increase of wealth, not its level, that raises wages. [SMITH I.8] · `core` · `verified`
- **CLA-5** The market wage depends on the supply of and demand for labour, and tends towards a natural wage set by the cost of what workers customarily need. [RICARDO-WAGES] · `core` · `verified`
- **CLA-6** In the long run, Ricardo held, the interest rate is governed by the rate of profit on capital. The amount that a central bank lends does not permanently alter it, and changes the value of money instead. [RICARDO-BANKS] [RICARDO-ACC] · `qualified` · `verified`
- **CLA-7** A stronger claim than CLA-2: too much of one good can be produced, but not too much of all goods at once, so a general shortage of demand is not expected to persist. This is Ricardo's position, following Say. [RICARDO-ACC] · `contested` · `verified`
- **CLA-8** In the short run the interest rate can depart from the level that profit would set. Ricardo named changes in the quantity and value of money, and in supply and demand for goods, as causes of such temporary variations. [RICARDO-ACC] · `qualified` · `verified`

### Reading the themes

| Theme | Figures to look at | Possible interpretation | Cannot be tested here |
|---|---|---|---|
| Inflation and prices | Whether one price group moved, or most moved together | A move in one group is a market price departing from its natural price (CLA-1). A general rise is consistent with a fall in the value of money (CLA-6). | Natural prices and the quantity of money |
| Labour market | Wage growth beside growth in GDP and business investment, and beside inflation | Faster growth in wealth raises the demand for labour and so wages (CLA-4), with living costs behind the lasting level (CLA-5) | The natural wage |
| Economic growth | Business investment and the household saving ratio | Growth rests on capital built up from saving (CLA-3), with purchasing power coming from production (CLA-2) | Total saving, as the ratio covers households only |
| Interest rates | How long a move in rates lasted | A move in the cash rate is a temporary variation (CLA-8), with the return on capital behind lasting levels (CLA-6) | The rate of profit |

### What it rejects

- That a lasting shortage of total demand can hold the economy back (CLA-7). CLA-2 alone does not support this.

### Blind spots

- It has little to say about lasting unemployment, which Keynes made his central objection [KEYNES 3].
- It was written for economies with metal-based money and no modern central bank. CLA-6 does not mean that today's cash rate has no effect on activity.

### Cannot speak to

- Month-to-month movements, seasonal adjustment effects, or the details of modern monetary policy.

### What would weaken this interpretation?

- For CLA-7: output staying weak and unemployment high for years, across most activities, while price and wage growth slowed.
- For CLA-4: several years of strong growth in output and investment with no rise in wages after inflation.

---

## 3. Neoclassical

**ID prefix:** NEO · **Reviewed on:** 30 December 2026

**In brief:** explains the economy from the choices of households and firms, who weigh costs and benefits at the margin and meet in markets.

**Scope:** the supply-and-demand core taught in mainstream introductory microeconomics. It does not cover modern macroeconomics (see New Classical and New Keynesian) or advanced general equilibrium theory.

### Tenets

- **NEO-1** Economic outcomes are explained by individual choices. People and firms pursue their own aims as well as their limits allow. [EE-NEO] · `core` · `verified`
- **NEO-2** Decisions are made at the margin: an action is taken when its extra benefit exceeds its extra cost. [EE-NEO] · `core` · `verified`
- **NEO-3** Prices adjust so that supply and demand move towards balance. [EE-NEO] [OPENSTAX 4.2] · `core` · `verified`
- **NEO-4** Under suitable conditions, including competition and good information, markets can allocate resources efficiently. Market failures such as monopoly power, effects on third parties and unequal information can prevent this. [OPENSTAX 3.5, 9.2, 12.1, 16.1] [EE-NEO] · `core` · `verified`
- **NEO-5** The main economic problem is using scarce resources well. Productivity is a major determinant of a nation's material living standards and its capacity to produce goods and services. [EE-NEO] [OPENSTAX 20.2] · `core` · `verified`
- **NEO-6** In a market for funds, the interest rate is the price that balances what savers supply and borrowers demand. A higher rate raises the amount supplied and lowers the amount demanded. This is one model of interest, and economic models differ on it. [OPENSTAX 4.2] · `qualified` · `verified`

### Reading the themes

| Theme | Figures to look at | Possible interpretation | Cannot be tested here |
|---|---|---|---|
| Inflation and prices | Price groups compared with each other and with the total | A price rising faster than others signals that the good has become scarcer or more wanted (NEO-3) | Whether supply or demand moved |
| Labour market | Wage growth, unemployment, vacancies and participation | Wages act as a price that balances labour supply and demand (NEO-3), and taking part in the labour force is a choice (NEO-1) | Why people chose as they did |
| Economic growth | GDP per person and business investment, ahead of total GDP | Lasting gains come from using resources better (NEO-5) | Productivity, which GDP per person measures only loosely, as hours and participation also move it |
| Interest rates | Lending rates beside investment and the household saving ratio | A higher rate rewards saving and makes borrowing dearer (NEO-2, NEO-6) | The amount of funds supplied and demanded, and the central bank's part in setting the rate |

### What it rejects

- Explanations that rest on classes or the economy as a whole, with no account of individual choices (NEO-1).

### Blind spots

- Critics say it treats the economy as a closed system, compares resting points rather than processes over time, and takes preferences as given [EE-NEO].
- NEO-4 says what can happen under certain conditions. It does not say that a particular Australian market meets them.

### Cannot speak to

- How quickly a market returns to balance, whether a market is efficient, or how income ought to be shared.

### What would weaken this interpretation?

- For NEO-3 in the labour market: high unemployment lasting for years while wage growth stayed unchanged. Limits on how freely wages can move could also explain this.
- For NEO-6: nothing that EconBrief holds. It cannot directly test whether the interest rate balances the supply of and demand for funds. Lending rates, investment and the household saving ratio are only indirect indicators, so do not treat movements in them as evidence for or against the model.

---

## 4. Marxist

**ID prefix:** MRX · **Reviewed on:** 30 December 2026

**In brief:** sees capitalism as a system driven by profit and by conflict between those who own capital and those who work for wages. Crises come from within the system.

**Scope:** Marx's own argument in *Capital*, volumes 1 and 3. Later Marxist writers revise or reject parts of it.

### Tenets

- **MRX-1** Profit comes from surplus value: workers produce more value than they are paid in wages. [SEP-MARX] · `core` · `verified`
- **MRX-2** A "reserve army" of labour regulates wages. It holds wages down in slack times and restrains wage claims in booms. It is a theoretical concept covering different forms of surplus labour, including unemployed and underemployed workers and parts of the population not fully absorbed into employment. It is not the sum of the unemployment and underemployment rates, and working part-time does not by itself place someone in it. [CAPITAL-1.25] · `core` · `verified`
- **MRX-3** The reserve army expands and contracts with the industrial cycle and with accumulation, not with population. [CAPITAL-1.25] · `core` · `verified`
- **MRX-4** As capital shifts from labour towards equipment and materials (a rising "organic composition"), the rate of profit tends to fall, if the rate of surplus value is unchanged. Counteracting influences, such as more intense exploitation, can slow, halt or reverse this, so it is only a tendency. [CAPITAL-3.13] [CAPITAL-3.14] · `contested` · `verified`
- **MRX-5** Crises arise from within capitalism. Marx interpreted them as violent, momentary solutions to its contradictions, which restore a disturbed balance for a time. This is a theoretical view of what crises do, not a result to expect from every downturn. [CAPITAL-3.15] · `qualified` · `verified`
- **MRX-6** Interest is a share of profit. There is no "natural" rate of interest: the split between lenders and borrowers is settled by competition between them. [CAPITAL-3.22] · `core` · `verified`

### Reading the themes

| Theme | Figures to look at | Possible interpretation | Cannot be tested here |
|---|---|---|---|
| Inflation and prices | Price growth beside wage growth | Wages rising more slowly than prices is consistent with a shift against workers in the division of what they produce (MRX-1) | Surplus value, the wage share and output per worker. Real wages alone do not show the division. |
| Labour market | Unemployment, underemployment and wage growth, side by side and not added together | More slack beside slower wage growth is consistent with the reserve army restraining wages (MRX-2, MRX-3) | The size of the reserve army, which the official rates capture only in part |
| Economic growth | Business investment and the pattern of downturns | Investment is accumulation in pursuit of profit, and downturns belong to the system (MRX-4, MRX-5) | The rate of profit and the composition of capital |
| Interest rates | Lending rates, for businesses only | A change alters how profit is split between lenders and businesses (MRX-6) | Profits. The tenets here do not cover household mortgages. |

### What it rejects

- That unemployment is mainly voluntary or a passing imbalance (MRX-2), and that crises come only from outside shocks (MRX-5).

### Blind spots

- The labour theory of value behind MRX-1 is widely disputed, as is the argument for a falling rate of profit [SEP-MARX].
- The tenets give no timing: they cannot say when a crisis will occur.

### Cannot speak to

- Surplus value, the rate of profit or the wage share, as EconBrief holds none of them. MRX-1 and MRX-4 can frame an interpretation but cannot be tested here.

### What would weaken this interpretation?

- For MRX-2: over several years, wage growth that did not slow as unemployment and underemployment rose, and did not pick up as they fell. One episode is not enough, as bargaining arrangements, productivity and the mix of industries also affect wages.
- For MRX-1, MRX-4 and MRX-5: nothing that EconBrief holds. Say so.

---

## 5. Austrian

**ID prefix:** AST · **Reviewed on:** 30 December 2026

**In brief:** sees markets as a process of discovery, in which prices carry knowledge that no one holds in full. It blames booms and busts on credit that saving does not support.

**Scope:** the market-process ideas shared across the school, and the business cycle theory of Mises and Hayek. Schumpeter's different theory of cycles is not covered.

**Main limitation:** the cycle theory (AST-4 to AST-6) turns on two things that EconBrief cannot observe: the natural rate of interest and the growth of credit beyond voluntary saving. The data cannot show that this mechanism operated, so any reading that uses these tenets must say so and can never be more than "Partly consistent".

### Tenets

- **AST-1** Knowledge is spread among many people. Market prices bring it together and let them coordinate their plans. [EE-AUS] · `core` · `verified`
- **AST-2** The market is a process in time under uncertainty. It tends towards balance but never reaches it. [EE-AUS] · `core` · `verified`
- **AST-3** People value goods now above the same goods later, which is a basis for interest. In Böhm-Bawerk's version, the balancing rate reflects both this preference among savers and the returns that investors expect from longer production. Mises later explained interest by the preference alone. [WHITE-ABCT] [EE-AUS] · `qualified` · `partly verified`
- **AST-4** When banks expand credit beyond voluntary saving, the interest rate falls below its natural level and makes unprofitable projects look profitable. [MISES-TMC] [WHITE-ABCT] · `core` · `verified`
- **AST-5** The boom that follows cannot last. Labour and other resources are drawn into uses that depend on continued monetary expansion ("malinvestment"), and are released when it slows or stops. [WHITE-ABCT] [HAYEK-NOBEL] · `core` · `verified`
- **AST-6** Mises argued that the longer loan rates stay below the natural rate, and the more unsustainable investment is undertaken, the worse the consequences when the boom ends. This is his theoretical claim, not an established finding. [MISES-TMC] [WHITE-ABCT] · `contested` · `verified`
- **AST-7** New ways of producing, found by entrepreneurs, are the main source of rising welfare. [EE-AUS] · `core` · `verified`

### Reading the themes

| Theme | Figures to look at | Possible interpretation | Cannot be tested here |
|---|---|---|---|
| Inflation and prices | Differences between price groups, not only the total | Relative prices carry the information that people act on (AST-1) | What the prices signalled to buyers and sellers |
| Labour market | Changes in employment, hours and vacancies after a period of strong investment | Job losses may be workers leaving uses that could not last (AST-5) | Which activities lost workers, and whether credit had supported them |
| Economic growth | Business investment over time | A rise and fall in investment may reflect malinvestment (AST-4, AST-5) | Credit growth and voluntary saving. Do not use the household saving ratio as a stand-in: it leaves out saving by businesses, governments and overseas lenders, and does not show what saving funded. |
| Interest rates | How long lending rates stayed low, and what investment did next | A long period of low rates before an investment boom fits the pattern that the theory describes (AST-4, AST-6) | Whether rates were below the natural rate. A low rate is not evidence of that. |

### What it rejects

- That totals such as GDP explain anything by themselves (AST-1), and that a central authority can know the right interest rate (AST-1, AST-4).

### Blind spots

- Its cycle theory rests on a natural rate of interest. Critics since Sraffa have questioned whether a single one exists [EE-AUS].
- Many of its members are sceptical of statistical testing [EE-AUS], so data rarely settles a dispute.

### Cannot speak to

- Whether rates were in fact below the natural rate, or how much credit grew.

### What would weaken this interpretation?

- For AST-4: a long period of low lending rates with no rise in investment. The theory needs rates below the natural rate, which is not observed, so this weakens the interpretation of that period only.
- For AST-5: a downturn without a preceding investment boom would weaken this interpretation, but would not test whether credit expansion caused the downturn. EconBrief does not hold the credit data needed to establish that mechanism.

---

## 6. Keynesian

**ID prefix:** KEY · **Reviewed on:** 30 December 2026

**In brief:** total spending decides output and jobs in the short run, and it can settle at a level that leaves people out of work.

**Scope:** Keynes's *General Theory* (1936). It does not cover the later textbook synthesis or its Phillips curve. See also New Keynesian and Post-Keynesian.

### Tenets

- **KEY-1** Firms decide how many people to employ from the sales proceeds they expect. "Effective demand" is the level of expected demand at the point where it meets the proceeds that make that employment worth offering. Its two components are consumption and investment. [KEYNES 3] · `core` · `verified`
- **KEY-2** Nothing guarantees that demand will be enough for full employment, which is a special case. [KEYNES 3] · `core` · `verified`
- **KEY-3** When income rises, consumption rises by less than the full amount. A change in investment therefore changes total income by a multiple of itself. The size of that multiple, the multiplier, depends on how much of each extra dollar leaks out of domestic spending into saving, imports and taxes. Keynes discussed the first two, and textbooks add taxes. Never infer its size from consumption and investment figures alone. [KEYNES 10] [KEYNES 18] [OPENSTAX D] · `core` · `verified`
- **KEY-4** Investment depends on expected returns compared with the interest rate. Those expectations rest on very uncertain knowledge, so confidence matters and can shift. [KEYNES 12] [KEYNES 18] · `core` · `verified`
- **KEY-5** The interest rate depends on people's preference for holding money and on the quantity of money. [KEYNES 18] · `core` · `verified`
- **KEY-6** When employment changes, money wages tend to move in the same direction, but not in great proportion. Workers bargain harder as employment improves, though mainly over relative wages. Keynes offered this as an observed condition that keeps prices stable, not as a law. [KEYNES 18] · `qualified` · `verified`
- **KEY-7** Cutting money wages does not reliably raise employment. It works only through its effects on consumption, investment or the interest rate. [KEYNES 19] · `core` · `verified`
- **KEY-8** With widespread unemployment, extra demand mainly raises employment. As bottlenecks appear it raises prices more, and once output can rise no further it raises only prices, which Keynes called "true inflation". Wages and prices can also start rising before full employment. [KEYNES 21] · `core` · `verified`

### Reading the themes

| Theme | Figures to look at | Possible interpretation | Cannot be tested here |
|---|---|---|---|
| Inflation and prices | Consumption, investment, output and employment beside inflation | Rising prices with fast growth in spending but slowing growth in output and employment are consistent with demand meeting its limits (KEY-8). Spending and employment rising together does not show this. | Spare capacity, and cost increases such as import prices, which could produce the same figures |
| Labour market | Unemployment beside consumption and investment | Higher unemployment with weak spending is consistent with too little demand (KEY-1, KEY-2). Wages may respond only mildly (KEY-6). | Expected demand, as the figures show only actual spending |
| Economic growth | Consumption and investment separately | Investment is the more changeable part, and its changes spread to income (KEY-3, KEY-4) | The size of the multiplier, as the leakages into saving, imports and taxes are not held in full, and confidence |
| Interest rates | Lending rates beside business investment | A rise is one influence on investment, which confidence can outweigh (KEY-4) | Expected returns, and the preference for holding money (KEY-5) |

### What it rejects

- That supply creates its own demand (KEY-2), and that lower wages alone cure unemployment (KEY-7).

### Blind spots

- Its focus is the short run, with skills, equipment and technique taken as given [KEYNES 18], so it says little about long-run growth.
- Critics argue that its rules of behaviour are not derived from people's choices [LUCAS-SARGENT].

### Cannot speak to

- How confident businesses were, or the effect of government spending. EconBrief holds neither.

### What would weaken this interpretation?

- For KEY-1 and KEY-2: unemployment rising while consumption and investment both grew strongly. Fast growth in the number of people seeking work could also explain this, so check participation.
- For KEY-8: inflation rising while spending was weak and unemployment high, which points towards costs rather than demand.

---

## 7. Monetarist

**ID prefix:** MON · **Reviewed on:** 30 December 2026

**In brief:** changes in the quantity of money are a major cause of changes in total money income, and in the long run they show up in prices.

**Scope:** the tradition associated with Milton Friedman, mainly his 1968 address, with Brunner's statement of the same year for MON-1. It does not claim to represent everyone who uses monetary analysis.

**Main limitation:** EconBrief holds no money series. The figures can describe nominal income, prices and unemployment, but cannot show that money moved them. A reading that uses MON-1 must say so and can never be more than "Partly consistent".

### Tenets

- **MON-1** Changes in the quantity of money are a major cause of changes in output, employment and prices, and so in money income (nominal GDP). Laidler states the stronger form: that they are the dominant cause of changes in money income. [BRUNNER] [LAIDLER] · `core` · `verified`
- **MON-2** There is a temporary trade-off between inflation and unemployment, but no permanent one. It comes from unanticipated inflation. As expectations adjust, unemployment returns to its natural rate. [FRIEDMAN] · `core` · `verified`
- **MON-3** Holding unemployment below its natural rate leads to inflation that keeps rising. [FRIEDMAN] [MANKIW-REIS] · `core` · `verified`
- **MON-4** Friedman argued that a central bank cannot peg interest rates for more than very limited periods. Using Wicksell's idea of a natural rate of interest, he reasoned that holding the market rate below it takes ever faster money growth. The level of interest rates is therefore a misleading sign of whether policy is tight or easy. [FRIEDMAN] · `core` · `verified`
- **MON-5** Policy affects the economy only after a delay, which central banks tend to overlook and so overreact. Friedman therefore proposed steady, moderate growth in the quantity of money. Monetarists generally favoured pre-stated rules or targets, but the steady-growth rule is his proposal, not a position that everyone shares. [FRIEDMAN] [LAIDLER] · `contested` · `verified`
- **MON-6** The first task of monetary policy is to keep money itself from being a major source of disturbance. [FRIEDMAN] · `core` · `verified`

### Reading the themes

| Theme | Figures to look at | Possible interpretation | Cannot be tested here |
|---|---|---|---|
| Inflation and prices | Growth in nominal GDP, real GDP and the CPI | Nominal growth above real growth means that much of the rise in money income was prices. A monetarist would look to money growth for the cause (MON-1). | Money growth. The gap between nominal and real growth approximates growth in the GDP deflator, which covers everything Australia produces, including exports. It is not consumer price inflation, and the two can differ widely. |
| Labour market | Unemployment beside inflation over several years | A fall in unemployment that comes with rising inflation may be temporary (MON-2, MON-3) | The natural rate, and whether the inflation was expected |
| Economic growth | Nominal and real GDP separately | Money is linked to the nominal figure, not to lasting real growth (MON-1, MON-2) | Money growth and its ratio to income |
| Interest rates | The cash rate beside inflation | The cash rate alone does not show whether policy is tight or loose (MON-4). Allow for delay (MON-5). | Money growth, which Friedman thought the better guide |

### What it rejects

- That higher inflation can buy lower unemployment for good (MON-2).

### Blind spots

- The ratio of money income to money ("velocity") has been unstable in recent decades, which weakens MON-1 as a guide [MANKIW-REIS].

### Cannot speak to

- Money growth itself, so MON-1 cannot be tested here.

### What would weaken this interpretation?

- For MON-2 and MON-3: inflation staying steady or falling for years while unemployment stayed unusually low. A fall in the natural rate, which is not observed, could also explain this.
- For MON-1: nothing that EconBrief holds. Say so.

---

## 8. New Classical

**ID prefix:** NCL · **Reviewed on:** 30 December 2026

**In brief:** rebuilds macroeconomics from people who make the best use of the information they have, in markets that clear.

**Scope:** two related but separate approaches: the rational expectations models of Lucas and Sargent (NCL-1 to NCL-5), and real business cycle theory (NCL-6). Real business cycle theory is one branch, not another name for the school. Say which one a reading uses.

### Tenets

- **NCL-1** Markets clear, and people act in their own interest given what they know. [LUCAS-SARGENT] · `core` · `verified`
- **NCL-2** Expectations are rational: people make the best use of limited information, and are not wrong in a consistent direction. [LUCAS-SARGENT] · `core` · `verified`
- **NCL-3** An unexpected change in the general price level can move output for a time. Suppliers cannot fully tell a general price rise from a rise in the relative price of what they sell, so they mistake one for the other and supply more. An expected change does not have this effect. [LUCAS-1973] [LUCAS-SARGENT] · `core` · `verified`
- **NCL-4** A link between inflation and output is therefore not a trade-off that policy can use systematically. [LUCAS-SARGENT] · `core` · `verified`
- **NCL-5** The effects of a surprise can last, because people spread their response over time through investment and job search. [LUCAS-SARGENT] · `qualified` · `verified`
- **NCL-6** Real business cycle proposition: real shocks, above all to technology, drive much of the business cycle, and money matters little for real activity. Many later models in this tradition give technology a smaller role. [REBELO] [GOODFRIEND-KING] · `contested` · `verified`

### Reading the themes

| Theme | Figures to look at | Possible interpretation | Cannot be tested here |
|---|---|---|---|
| Inflation and prices | Sharp changes in inflation beside output | If a change was a surprise, output may have moved for a time (NCL-3) | Whether it was a surprise. Never infer this from the size of the move. |
| Labour market | Employment and hours beside wages and prices | Changes may reflect how workers and firms saw their relative pay and prices (NCL-1, NCL-3), with effects that last (NCL-5) | What people believed at the time |
| Economic growth | Real GDP and GDP per person | In a real business cycle reading, changes in technology move the cycle as well as the trend (NCL-6) | Technology and productivity |
| Interest rates | The cash rate beside output | An expected change should have little effect on output (NCL-3, NCL-4) | Whether it was expected |

### What it rejects

- Explanations that rest on sticky wages or rules of thumb without a reason why people would accept them (NCL-1).

### Blind spots

- Long, severe downturns are hard to square with markets that always clear, which its founders acknowledged as the case that led Keynes away from this approach [LUCAS-SARGENT].
- How large technology shocks are, and how to measure them, is disputed [REBELO].

### Cannot speak to

- Whether a change was expected, or how productivity moved. Most readings will therefore be conditional, and "No clear reading" will often be the right result.

### What would weaken this interpretation?

- For NCL-3 and NCL-4: output moving after policy changes that the user's documents show were announced well ahead, repeatedly and with no other large shock at the time. One case is weak evidence, as another shock could explain it.
- For NCL-6: nothing that EconBrief holds. Say so.

---

## 9. New Keynesian

**ID prefix:** NKE · **Reviewed on:** 30 December 2026

**In brief:** combines forward-looking people and firms with prices that adjust slowly.

**Scope:** the modern synthesis set out by Goodfriend and King, which they call the "New Neoclassical Synthesis". Its central mechanisms are NKE-1 to NKE-5. NKE-6 is a conclusion about the benefits of low inflation, not a mechanism.

### Tenets

- **NKE-1** Firms have some power over their prices and change them only gradually. The standard models give the cost of changing prices as the reason. Firms in surveys also point to contracts, understandings with customers, prices based on costs, and reluctance to move before competitors. [GOODFRIEND-KING] [ECB-PRICES] · `core` · `verified`
- **NKE-2** Because prices are slow to adjust, monetary policy can have an important effect on real activity in the short run. [GOODFRIEND-KING] · `core` · `verified`
- **NKE-3** There is little long-run trade-off between inflation and real activity. [GOODFRIEND-KING] · `core` · `verified`
- **NKE-4** Firms set prices as a mark-up over marginal cost, the cost of one more unit. When demand rises, firms that have not yet changed their prices still gain by selling more, as long as the price exceeds marginal cost. Higher output pushes up wages and marginal cost, so the average mark-up shrinks while output and employment rise. [GOODFRIEND-KING] · `core` · `verified`
- **NKE-5** People and firms look ahead, so the credibility of policy shapes its effect. [GOODFRIEND-KING] · `core` · `verified`
- **NKE-6** Low and stable inflation has benefits: fewer distorted relative prices and easier transactions. [GOODFRIEND-KING] · `qualified` · `verified`

### Reading the themes

| Theme | Figures to look at | Possible interpretation | Cannot be tested here |
|---|---|---|---|
| Inflation and prices | Underlying measures such as the trimmed mean, beside headline CPI | Underlying inflation moving slowly is consistent with gradual price adjustment (NKE-1) | How often firms change prices, and why |
| Labour market | Unemployment, vacancies and wage growth | Low unemployment with rising wage growth is consistent with strong demand raising costs (NKE-4) | Marginal cost and mark-ups. Wage growth leaves out productivity. |
| Economic growth | Short-run changes in consumption and investment, apart from the longer trend | Policy can affect demand for a time (NKE-2), but not output in the long run (NKE-3) | Potential output |
| Interest rates | The cash rate beside inflation, then spending | A cash rate rising by more than inflation, followed by slower spending, is consistent with policy affecting activity (NKE-2) | Inflation expectations. Never infer credibility (NKE-5) from the cash rate and bond yields alone, as yields also reflect overseas rates and compensation for risk. |

### What it rejects

- That prices always adjust at once (NKE-1), and that inflation can lift output for good (NKE-3).

### Blind spots

- Critics say that its standard models use a single representative household, which leaves out how income is shared, and describe banks as passing on savings rather than creating money [STORM].

### Cannot speak to

- Inflation expectations, policy credibility or spare capacity. NKE-5 can be mentioned, but not supported, from EconBrief's data.

### What would weaken this interpretation?

- For NKE-2: a large rise in the cash rate relative to inflation, followed over the next two years or so by no slowing in spending or underlying inflation. Other support for demand could also explain this.
- For NKE-1: underlying inflation moving as sharply and quickly as headline inflation.

---

## 10. Post-Keynesian

**ID prefix:** PKE · **Reviewed on:** 30 December 2026

**In brief:** takes Keynes and Kalecki further. Demand matters in the long run too, banks create money by lending, and inflation reflects conflict over income.

**Scope:** positions that overview sources describe as shared across a diverse family, whose strands include fundamentalist Keynesian, Kaleckian and Sraffian. The strands argue these points in different ways. Never present one strand's model as the whole school's.

### Tenets

- **PKE-1** Effective demand matters for output and employment in the long run as well as the short run, and nothing built into the economy guarantees full employment. The strands model the long run differently. [HEIN-2017] [EE-PKE] · `core` · `verified`
- **PKE-2** Banks create money when they lend, so the quantity of money largely follows the demand for credit. The central bank does not fix that quantity directly, but it strongly influences borrowing, and so money, by setting interest rates. [BOE-MONEY] [HEIN-2017] · `core` · `verified`
- **PKE-3** Inflation is mainly the outcome of conflicting claims on income, as when workers' wage claims clash with firms' profit targets. Jumps in input costs, such as commodity prices or a lower currency, can speed it up. [EE-PKE] · `core` · `verified`
- **PKE-4** The future is fundamentally uncertain, which is different from measurable risk. People rely on conventions and rules of thumb. [HEIN] [EE-PKE] · `core` · `verified`
- **PKE-5** History matters. What happens in the short run shapes the long run, so there is no natural rate of unemployment fixed in advance. [HEIN] [HEIN-2017] · `core` · `verified`
- **PKE-6** Investment creates its own saving, by raising income or changing how it is shared. This is a claim about what comes first. That saving equals investment in the national accounts is true by definition under every school, and is not evidence for it. [HEIN-2017] [EE-PKE] · `core` · `verified`
- **PKE-7** The interest rate, set largely by central bank policy, affects how income is shared between lenders, firms and workers. Through that, and through firms' own funds for investment, it affects spending. The overall effect on activity can differ with circumstances. [HEIN-2012] [HEIN-2017] · `qualified` · `verified`
- **PKE-8** Optimistic booms fed by credit can turn into downturns when expectations change or debts cannot be met. [EE-PKE] · `core` · `verified`

### Reading the themes

| Theme | Figures to look at | Possible interpretation | Cannot be tested here |
|---|---|---|---|
| Inflation and prices | Growth in wages, producer prices and consumer prices | Wages and prices chasing each other is consistent with competing claims on income (PKE-3) | Profit margins and the wage share. A gap between producer and consumer prices is not a margin, and wage growth leaves out productivity. |
| Labour market | Unemployment and underemployment over many years | Lasting slack is consistent with weak demand (PKE-1) that may reinforce itself (PKE-5) | Whether demand or something else kept slack high |
| Economic growth | Business investment first, then GDP | Investment leads, and income and saving follow (PKE-6) | What came first. The household saving ratio is only part of total saving. |
| Interest rates | Mortgage rates, and consumption after them | A rise shifts income from borrowers to lenders, which may weigh on spending if borrowers spend more of their income (PKE-7) | Household debt, and who gained and lost |

### What it rejects

- That inflation is set by growth in the money supply (PKE-2, PKE-3), and that there is a fixed natural rate of unemployment (PKE-5). It does not claim that central banks have no influence.

### Blind spots

- Its strands disagree, including about how capacity and growth behave in the long run [HEIN-2017]. Some mainstream critics have said that it is clearer about what it opposes than about its own theory, which its members reject [LAVOIE].

### Cannot speak to

- Profit margins, the wage share, credit or household debt, as EconBrief holds none of them. PKE-3 can be offered but not confirmed.

### What would weaken this interpretation?

- For PKE-3: inflation rising while growth in wages and producer prices was steady or falling. Wider profit margins, which are not observed, could still fit the tenet.
- For PKE-5: unemployment returning to a similar level after both deep and mild downturns.

---

## 11. Sources

The cited passages were read on 30 December 2026. This covers the passages behind the tenets, not every work in full.

| Key | Source | Kind |
|---|---|---|
| SMITH I.7, I.8, I.11, II.3 | Adam Smith, *The Wealth of Nations* (1776), [Project Gutenberg](https://www.gutenberg.org/files/3300/3300-h/3300-h.htm) | Original |
| RICARDO-WAGES, RICARDO-ACC, RICARDO-BANKS | David Ricardo, *On the Principles of Political Economy, and Taxation* (1817): the chapters on wages, on the effects of accumulation on profits and interest, and on currency and banks, [Project Gutenberg](https://www.gutenberg.org/files/33310/33310-h/33310-h.htm) | Original |
| EE-NEO | Boerger and the Exploring Economics team, [Neoclassical Economics](https://www.exploring-economics.org/en/orientation/neoclassical-economics/) (2016) | Overview by a pluralist project, which is critical of the school |
| OPENSTAX 3.5, 4.2, 9.2, 12.1, 16.1 | OpenStax, *Principles of Economics 3e*: [3.5](https://openstax.org/books/principles-economics-3e/pages/3-5-demand-supply-and-efficiency), [4.2](https://openstax.org/books/principles-economics-3e/pages/4-2-demand-and-supply-in-financial-markets), [9.2](https://openstax.org/books/principles-economics-3e/pages/9-2-how-a-profit-maximizing-monopoly-chooses-output-and-price), [12.1](https://openstax.org/books/principles-economics-3e/pages/12-1-the-economics-of-pollution), [16.1](https://openstax.org/books/principles-economics-3e/pages/16-1-the-problem-of-imperfect-information-and-asymmetric-information) | Mainstream introductory textbook |
| OPENSTAX 20.2 | OpenStax, *Principles of Economics 3e*, [20.2](https://openstax.org/books/principles-economics-3e/pages/20-2-labor-productivity-and-economic-growth), on labour productivity and growth | Mainstream introductory textbook |
| OPENSTAX D | OpenStax, *Principles of Economics 3e*, [appendix D](https://openstax.org/books/principles-economics-3e/pages/d-the-expenditure-output-model), on the multiplier and its leakages | Mainstream introductory textbook |
| SEP-MARX | Stanford Encyclopedia of Philosophy, [Karl Marx](https://plato.stanford.edu/entries/marx/) | Scholarly overview |
| CAPITAL-1.25 | Karl Marx, *Capital*, vol. 1, [ch. 25](https://www.marxists.org/archive/marx/works/1867-c1/ch25.htm) | Original (translation) |
| CAPITAL-3.13, 3.14, 3.15, 3.22 | Karl Marx, *Capital*, vol. 3, [ch. 13](https://www.marxists.org/archive/marx/works/1894-c3/ch13.htm), [ch. 14](https://www.marxists.org/archive/marx/works/1894-c3/ch14.htm), [ch. 15](https://www.marxists.org/archive/marx/works/1894-c3/ch15.htm), [ch. 22](https://www.marxists.org/archive/marx/works/1894-c3/ch22.htm) | Original (translation) |
| EE-AUS | Exploring Economics, [Austrian Economics](https://www.exploring-economics.org/en/orientation/austrian-economics/) | Overview by a pluralist project |
| WHITE-ABCT | Lawrence H. White, *The Clash of Economic Ideas*, ch. 3, "The Roaring Twenties and Austrian Business Cycle Theory", [draft](https://econfaculty.gmu.edu/pboettke/workshop/Fall2009/White.pdf) (2009) | Scholarly. Describes and quotes Mises, Hayek and Böhm-Bawerk. |
| MISES-TMC | Ludwig von Mises, *The Theory of Money and Credit*, translated by H. E. Batson (1971 printing), pp. 360–366, on interest policy, production and crises. Free to read at the [Mises Institute](https://mises.org/online-book/theory-money-and-credit/chapter-19-money-credit-and-interest/5-credit-and-economic-crises). The passages were read in a scan of the 1971 printing. | Original (translation) |
| HAYEK-NOBEL | Friedrich von Hayek, [The Pretence of Knowledge](https://www.nobelprize.org/prizes/economic-sciences/1974/hayek/lecture/), Nobel Prize lecture (1974) | Original |
| KEYNES 3, 10, 12, 18, 19, 21 | John Maynard Keynes, *The General Theory of Employment, Interest and Money* (1936), [ch. 3](https://www.marxists.org/reference/subject/economics/keynes/general-theory/ch03.htm), [ch. 10](https://www.marxists.org/reference/subject/economics/keynes/general-theory/ch10.htm), [ch. 12](https://www.marxists.org/reference/subject/economics/keynes/general-theory/ch12.htm), [ch. 18](https://www.marxists.org/reference/subject/economics/keynes/general-theory/ch18.htm), [ch. 19](https://www.marxists.org/reference/subject/economics/keynes/general-theory/ch19.htm), [ch. 21](https://www.marxists.org/reference/subject/economics/keynes/general-theory/ch21.htm) | Original |
| FRIEDMAN | Milton Friedman, [The Role of Monetary Policy](https://www.aeaweb.org/aer/top20/58.1.1-17.pdf), *American Economic Review* 58(1) (1968) | Original |
| BRUNNER | Karl Brunner, [The Role of Money and Monetary Policy](https://fraser.stlouisfed.org/files/docs/publications/frbslreview/rev_stls_196807.pdf), *Federal Reserve Bank of St. Louis Review* 50(7) (1968), pp. 8–24 | Original |
| LAIDLER | David Laidler, [Monetarism: An Interpretation and Assessment](https://www.rba.gov.au/publications/rdp/1980/8009.html), RBA Research Discussion Paper 8009 (1980). Only the introduction was read. | Scholarly |
| MANKIW-REIS | N. Gregory Mankiw and Ricardo Reis, [Friedman's Presidential Address in the Evolution of Macroeconomic Thought](https://personal.lse.ac.uk/reisr/papers/18-Friedman.pdf), *Journal of Economic Perspectives* 32(1) (2018) | Scholarly |
| LUCAS-1973 | Robert E. Lucas, [Some International Evidence on Output-Inflation Tradeoffs](https://www.aeaweb.org/aer/top20/63.3.326-334.pdf), *American Economic Review* 63(3) (1973) | Original |
| LUCAS-SARGENT | Robert E. Lucas and Thomas J. Sargent, [After Keynesian Macroeconomics](https://www.bostonfed.org/economic/conf/conf19/conf19d.pdf), Federal Reserve Bank of Boston conference (1978) | Original |
| REBELO | Sergio Rebelo, [Real Business Cycle Models: Past, Present, and Future](https://ssc.wisc.edu/~cengel/Econ702/Rebelo.pdf), *Scandinavian Journal of Economics* 107(2) (2005) | Scholarly survey from within the tradition |
| GOODFRIEND-KING | Marvin Goodfriend and Robert G. King, [The New Neoclassical Synthesis and the Role of Monetary Policy](https://fraser.stlouisfed.org/files/docs/meltzer/nber_macro_1997_goodfriend_new_neoclassical.pdf), *NBER Macroeconomics Annual* (1997) | Original for the New Keynesian synthesis |
| ECB-PRICES | European Central Bank, [box on a survey of firms' price setting](https://www.ecb.europa.eu/press/economic-bulletin/focus/2019/html/ecb.ebbox201907_04~1d48c6bf77.en.html), *Economic Bulletin* 7/2019 | Central bank survey of leading euro area firms, not Australian ones |
| STORM | Servaas Storm, [Cordon of Conformity: Why DSGE Models Are Not the Future of Macroeconomics](https://www.ineteconomics.org/uploads/papers/WP_148-Storm-DSGE.pdf), INET Working Paper 148 (2021) | Scholarly, by a strong critic of the school |
| EE-PKE | Exploring Economics, [Post-Keynesian Economics](https://www.exploring-economics.org/en/orientation/post-keynesian-economics/) | Overview by a pluralist project |
| HEIN-2017 | Eckhard Hein, [Post-Keynesian Macroeconomics since the Mid-1990s: Main Developments](http://www.boeckler.de/pdf/p_fmm_imk_wp_01_2017.pdf), FMM Working Paper 1 (2017) | Scholarly survey, also published in a journal |
| HEIN-2012 | Eckhard Hein, [The Rate of Interest as a Macroeconomic Distribution Parameter](https://mpra.ub.uni-muenchen.de/23372/1/MPRA_paper_23372.pdf), MPRA Paper 23372 (2010), later published in a journal (2012) | Scholarly |
| HEIN | Eckhard Hein, [lecture slides on post-Keynesian economics](https://www.boeckler.de/pdf/v_2021_10_28_hein.pdf) (2021) | Scholarly, slides |
| LAVOIE | Marc Lavoie, [History and Fundamentals of Post-Keynesian Macroeconomics](https://www.boeckler.de/data/downloads/OEA/Veranstaltungen/2026/v_2026_10_22_lavoie_intro.pdf), lecture slides (2026) | Scholarly, slides |
| BOE-MONEY | Bank of England, [Money creation in the modern economy](https://www.bankofengland.co.uk/-/media/boe/files/quarterly-bulletin/2014/money-creation-in-the-modern-economy.pdf), *Quarterly Bulletin* 2014 Q1 | Central bank. Supports how lending creates money, not the school as a whole. |

**Weakest sourcing, to review first**

- **Austrian:** AST-3 is provisional. It rests on White's account of Böhm-Bawerk and of Mises's later view, so check Böhm-Bawerk's own work and Mises's *Human Action*, ch. 19 and 20. AST-4 and AST-6 were checked against Mises's *The Theory of Money and Credit*, but not against *Human Action*, where he revised the theory.
- **Post-Keynesian:** no textbook was read. Lavoie's *Post-Keynesian Economics: New Foundations* is the usual one and is not free online.
- **Monetarist:** Friedman's 1968 address does not state MON-1, so it is not cited there. It says only that a central bank could, in principle, peg nominal national income. The strong form rests on Laidler.
- **Neoclassical:** NEO-1 and NEO-2 still rest on an overview written by critics.
