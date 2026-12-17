# Study data contract

The report loads `data.js` from the same folder or from an inlined copy. No requests or model fitting take place when the file opens. Each displayed accuracy or error rate is calculated from the exact counts in one group. Never combine groups or turn unknown calls and outcomes into zero.

```ts
type L = {en:string, he:string} | string | number
type Link = [L, string] // translated label, then URL or relative path from this folder
type Block = {
    title:L, body:L | L[], links?:Link[],
    columns?:L[], rows?:L[][] 
}
type Study = {
    date?:string, // ISO date, default 2026-12-15
    summary:L[],  // first item is the lead conclusion 
    groups:{
        title:L, note:L, total:number, // total attempts (can be 0), first group is primary
        horizon?:"q1"|"current"|"future"|"long", // Q1 of Y+1, FY Y, FY Y+1, FY Y+2 vs corresponding prior period
        rows:{
            id:string, name:L, // first row is candidate, keep paired controls on identical support
            tp:number, fp:number, fn:number, tn:number, // nonnegative graded counts
            severe?:number, // missed severe cases among the graded records
            lo?:number, hi?:number, // descriptive accuracy interval, in 0-100 (%), note explains construction
            issued?:number, // issued calls before missing outcomes
            note?:L
        }[]
    }[],
    cases:{
        group?:number, // index into groups, zero-based, default 0 
        name:string, date:string, // issuer, decision in YYYY-MM-DD
        industry?:L, delta:number|null, // actual operating margin change in points, strict <-0.5 
        actual?:boolean|null, // explicit outcome if present, null means no grade
        lead?:number, // days until the outcome filing, not a measured market lead
        severe?:boolean, // actual transition to operating loss (independent of a given call)
        calls:Record<string,boolean|null>, // row id to true (warning), false (no warning), null (absent)
        events?:{date:string,text:L,url?:string}[], // provide chronologically, including later reports
        links?:Link[]
    }[],
    factors:{
        name:L, category:L, why:L, when:L, false:L, test?:L, 
        group?:number, method?:string // exact group index and row id for a separate factor test
    }[],
    stories:{
        name:string, date:string, // issuer and original signal date YYYY-MM-DD
        en:{signal:string, then:string, action:string},
        he:{signal:string, then:string, action:string},
        category?:L, links?:Link[]
    }[],
    quality:Block[], growth:Block[], methods:Block[], recommendations:Block[],
    files:Link[]
}
window.STUDY = ... // one object, plain text in all fields
```

Use ISO dates for structured dates, full precision for classification and percentages in 0–100 units. Use dd/mm/yyyy in prose. Include interval and eligibility definitions in the group note. Relative links start from the report directory. Never assign a factor a group or method link by implication or attach a proxy without explicitly naming it. Missing intervals and zero-denominator metrics display as unavailable. A factor without its own counts may still have explanatory test text. The default indicator order is the researcher's order. A reader can sort the individual results by measured performance. Labels must distinguish tests on different samples.

Data text is escaped during rendering. For an inline report, escape any literal HTML end-of-script sequences in the study object before inserting it into the HTML. Copy local study files alongside the inline HTML or direct readers to the complete folder for relative file links.
