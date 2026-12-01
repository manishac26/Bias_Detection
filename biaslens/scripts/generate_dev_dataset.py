"""Generate the clearly-labeled synthetic development dataset.

This dataset exists to exercise the full pipeline (training, prediction,
evidence localization, evaluation). It is hand-authored and SYNTHETIC. Metrics
computed on it are not estimates of real-world performance.

Run from the project root:
    python scripts/generate_dev_dataset.py
"""

from __future__ import annotations

import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = PROJECT_ROOT / "data" / "development" / "biaslens_dev.jsonl"
MANIFEST_PATH = PROJECT_ROOT / "data" / "development" / "MANIFEST.json"

SOURCE = "synthetic_biaslens_dev_v1"
MODEL_LABELS = (
    "confirmation_bias",
    "anchoring_bias",
    "availability_heuristic",
    "overconfidence_bias",
    "in_group_bias",
    "sunk_cost_fallacy",
    "no_clear_bias",
)


def rec(scenario: str, reasoning: str, labels: list[str], evidence: list[str]) -> dict:
    return {
        "scenario": scenario,
        "reasoning": reasoning,
        "labels": labels,
        "evidence_spans": evidence,
        "source": SOURCE,
    }


RECORDS: list[dict] = [
    # ------------------------------------------------------------------
    # Confirmation bias
    # ------------------------------------------------------------------
    rec("Choosing a customer feedback tool.", "I only looked at the reviews that praised the product because I already knew it was the right choice. The negative reviews must be from people who used it wrong.", ["confirmation_bias"], ["I only looked at the reviews that praised the product"]),
    rec("Deciding whether to enter a new market.", "The market research supports our plan, so I am not going to spend time on the competing report that reaches the opposite conclusion.", ["confirmation_bias"], ["I am not going to spend time on the competing report that reaches the opposite conclusion"]),
    rec("Reading about remote work policy.", "I searched for articles confirming that remote work lowers productivity; I ignored the studies showing no effect.", ["confirmation_bias"], ["I ignored the studies showing no effect"]),
    rec("Reviewing an acquisition proposal.", "Every time someone raises a concern about the acquisition, I explain it away. The deal still fits what I believed from the start.", ["confirmation_bias"], ["Every time someone raises a concern about the acquisition, I explain it away"]),
    rec("Collecting team feedback on a plan.", "We asked the team for feedback, but only the positive comments were included in the final summary.", ["confirmation_bias"], ["only the positive comments were included in the final summary"]),
    rec("Evaluating a job candidate.", "I knew the candidate was a strong fit, so I focused on the interview answers that supported that impression.", ["confirmation_bias"], ["I focused on the interview answers that supported that impression"]),
    rec("Presenting pilot results to the board.", "The pilot results that matched our hypothesis were presented to the board; the contradictory results were treated as noise.", ["confirmation_bias"], ["the contradictory results were treated as noise"]),
    rec("Reassessing a long-standing strategy.", "I have believed this strategy is correct for years, and I interpret each new data point as further proof.", ["confirmation_bias"], ["I interpret each new data point as further proof"]),
    rec("Selecting a software vendor.", "Let us proceed with the vendor we prefer; the report that questions their reliability is probably biased.", ["confirmation_bias"], ["the report that questions their reliability is probably biased"]),
    rec("Reviewing forecast accuracy.", "I only remember the times the forecasting method worked and forget the times it failed.", ["confirmation_bias"], ["I only remember the times the forecasting method worked and forget the times it failed"]),
    rec("Debating a pricing change.", "The evidence against my view is weak because it does not fit the pattern I have already accepted.", ["confirmation_bias"], ["The evidence against my view is weak because it does not fit the pattern I have already accepted"]),
    rec("Checking an analyst's numbers.", "I asked the analyst to recheck the numbers that challenged our conclusion, but accepted the favorable numbers without review.", ["confirmation_bias"], ["accepted the favorable numbers without review"]),
    rec("Reviewing a customer survey.", "Our customer survey confirms the direction we wanted; we did not include customers who left the service.", ["confirmation_bias"], ["we did not include customers who left the service"]),
    rec("Researching a contested claim.", "I keep reading sources that agree with my position, and I skip the ones that do not.", ["confirmation_bias"], ["I skip the ones that do not"]),
    rec("Deciding on an expansion.", "The data that supports our expansion is convincing; the data that does not support it must be an outlier.", ["confirmation_bias"], ["the data that does not support it must be an outlier"]),

    # ------------------------------------------------------------------
    # Anchoring bias
    # ------------------------------------------------------------------
    rec("Negotiating a starting salary.", "The first salary figure mentioned was 120,000 dollars, so every offer since then has felt low, even though the market range is much wider.", ["anchoring_bias"], ["every offer since then has felt low"]),
    rec("Setting a project budget.", "We started the budget at the number the vendor quoted, and all our estimates have stayed close to that initial figure.", ["anchoring_bias"], ["all our estimates have stayed close to that initial figure"]),
    rec("Assessing a company valuation.", "The first valuation we heard was 50 million dollars, so I cannot imagine the company being worth less.", ["anchoring_bias"], ["I cannot imagine the company being worth less"]),
    rec("Forecasting product adoption.", "I used the initial forecast of 10,000 users as the reference point; the later evidence did not change my estimate much.", ["anchoring_bias"], ["the later evidence did not change my estimate much"]),
    rec("Making an offer on a house.", "The asking price of the house was 800,000 dollars, so 760,000 dollars feels like a bargain even though comparable homes sell for 700,000 dollars.", ["anchoring_bias"], ["760,000 dollars feels like a bargain"]),
    rec("Planning a consulting engagement.", "The consultant opened with a three-month timeline, and now every plan we discuss is built around that first estimate.", ["anchoring_bias"], ["every plan we discuss is built around that first estimate"]),
    rec("Interviewing candidates.", "The first candidate we interviewed set the standard, and I have compared everyone else to that initial impression.", ["anchoring_bias"], ["I have compared everyone else to that initial impression"]),
    rec("Estimating engineering effort.", "Because the project was first described as a six-week effort, I keep treating any longer schedule as unreasonable.", ["anchoring_bias"], ["I keep treating any longer schedule as unreasonable"]),
    rec("Negotiating a contract.", "The initial quote of two million dollars became the anchor for the negotiation, and we barely moved from it.", ["anchoring_bias"], ["we barely moved from it"]),
    rec("Revising a growth forecast.", "Our first estimate was 20 percent growth, and subsequent revisions have stayed within a point or two of it.", ["anchoring_bias"], ["subsequent revisions have stayed within a point or two of it"]),
    rec("Pricing a new prototype.", "The prototype was priced at 99 dollars, so the team assumes the final product should be near that number.", ["anchoring_bias"], ["the team assumes the final product should be near that number"]),
    rec("Discussing market share.", "I heard the first speaker estimate 30 percent market share, and that number shaped the rest of the discussion.", ["anchoring_bias"], ["that number shaped the rest of the discussion"]),
    rec("Bidding at an auction.", "The starting bid was 500 dollars, and I kept bidding around that amount instead of deciding what the item is worth to me.", ["anchoring_bias"], ["I kept bidding around that amount instead of deciding what the item is worth"]),
    rec("Reviewing a project schedule.", "The first draft schedule said eight weeks, so I resisted the new evidence that the work would take five months.", ["anchoring_bias"], ["I resisted the new evidence that the work would take five months"]),
    rec("Setting next year's budget.", "We anchored the discussion on last year's budget and adjusted only slightly, despite the change in scope.", ["anchoring_bias"], ["adjusted only slightly, despite the change in scope"]),

    # ------------------------------------------------------------------
    # Availability heuristic
    # ------------------------------------------------------------------
    rec("Assessing startup risk.", "I keep hearing about startup failures in the news, so I assume most startups fail within a year.", ["availability_heuristic"], ["most startups fail within a year"]),
    rec("Planning travel arrangements.", "The last two flights I took were delayed, so I believe delays are now the norm.", ["availability_heuristic"], ["I believe delays are now the norm"]),
    rec("Choosing a career path.", "Because I can easily recall several successful influencers, I assume influencing is a reliable path to income.", ["availability_heuristic"], ["I assume influencing is a reliable path to income"]),
    rec("Prioritizing security risks.", "Our team recently handled a security incident, so I now think cyberattacks are the biggest risk we face.", ["availability_heuristic"], ["cyberattacks are the biggest risk we face"]),
    rec("Selecting a restaurant for an event.", "I saw three posts about that restaurant, so I assume everyone is talking about it.", ["availability_heuristic"], ["I assume everyone is talking about it"]),
    rec("Reviewing customer satisfaction.", "The most memorable customer complaint is the one I keep using to judge overall satisfaction.", ["availability_heuristic"], ["the one I keep using to judge overall satisfaction"]),
    rec("Debating remote work policy.", "I remember a few dramatic examples of remote employees underperforming, so I conclude remote work is less productive.", ["availability_heuristic"], ["I conclude remote work is less productive"]),
    rec("Assessing the job market.", "The news has covered several layoffs this month, so I think the job market is collapsing.", ["availability_heuristic"], ["I think the job market is collapsing"]),
    rec("Comparing travel risks.", "I can easily picture a plane crash, so I overestimate the danger of flying compared with driving.", ["availability_heuristic"], ["I overestimate the danger of flying compared with driving"]),
    rec("Considering a business expansion.", "A friend's business failed after expansion, so I assume expansion is usually a bad idea.", ["availability_heuristic"], ["I assume expansion is usually a bad idea"]),
    rec("Estimating project risk.", "The examples that come to mind most quickly are the ones we should use to estimate the probability.", ["availability_heuristic"], ["The examples that come to mind most quickly are the ones we should use to estimate the probability"]),
    rec("Evaluating a product trend.", "I have seen many viral posts about this product, so it must be a large and lasting trend.", ["availability_heuristic"], ["it must be a large and lasting trend"]),
    rec("Planning a similar project.", "Because the last project I remember failed, I expect this similar project to fail too.", ["availability_heuristic"], ["I expect this similar project to fail too"]),
    rec("Judging supplier reliability.", "I judge the frequency of supplier problems by the few incidents I can recall, not by the full log.", ["availability_heuristic"], ["by the few incidents I can recall, not by the full log"]),
    rec("Considering a new technology.", "The recent conference talk made the technology feel common, so I assumed adoption is widespread.", ["availability_heuristic"], ["I assumed adoption is widespread"]),

    # ------------------------------------------------------------------
    # Overconfidence bias
    # ------------------------------------------------------------------
    rec("Approving a go-to-market plan.", "I am certain this plan will succeed; there is no realistic chance it fails.", ["overconfidence_bias"], ["there is no realistic chance it fails"]),
    rec("Choosing between launch strategies.", "We do not need a backup option because my forecast is obviously correct.", ["overconfidence_bias"], ["my forecast is obviously correct"]),
    rec("Estimating a construction timeline.", "I have enough experience to know the outcome without checking the data.", ["overconfidence_bias"], ["without checking the data"]),
    rec("Forecasting product adoption.", "There is no doubt the product will capture the market in six months.", ["overconfidence_bias"], ["There is no doubt the product will capture the market in six months"]),
    rec("Committing to a delivery date.", "I can guarantee the deadline will be met even though we have not tested the new system.", ["overconfidence_bias"], ["I can guarantee the deadline will be met"]),
    rec("Validating a risk model.", "Our model is definitely accurate; we do not need to validate it on a separate sample.", ["overconfidence_bias"], ["we do not need to validate it on a separate sample"]),
    rec("Planning customer research.", "I know exactly how customers will react, so additional research would be a waste of time.", ["overconfidence_bias"], ["I know exactly how customers will react"]),
    rec("Resolving a team disagreement.", "The decision is obvious, and anyone who disagrees is simply mistaken.", ["overconfidence_bias"], ["anyone who disagrees is simply mistaken"]),
    rec("Forecasting investment returns.", "I am 100 percent sure the investment will return at least 30 percent.", ["overconfidence_bias"], ["I am 100 percent sure the investment will return at least 30 percent"]),
    rec("Deciding whether to pilot a rollout.", "We can skip the pilot because I am confident the rollout will work perfectly.", ["overconfidence_bias"], ["I am confident the rollout will work perfectly"]),
    rec("Assessing launch risk.", "Nothing can go wrong with this launch; the team has it under control.", ["overconfidence_bias"], ["Nothing can go wrong with this launch"]),
    rec("Presenting a cost estimate.", "My estimate is exact, so there is no need to give a range or account for uncertainty.", ["overconfidence_bias"], ["there is no need to give a range or account for uncertainty"]),
    rec("Approving a risky acquisition.", "I have never been wrong about this kind of decision, so the risk assessment is unnecessary.", ["overconfidence_bias"], ["the risk assessment is unnecessary"]),
    rec("Reviewing a market analysis.", "The evidence is clear enough; only a careless analyst would doubt the conclusion.", ["overconfidence_bias"], ["only a careless analyst would doubt the conclusion"]),
    rec("Setting a sales target.", "We will definitely beat the target, and I do not want to discuss downside scenarios.", ["overconfidence_bias"], ["I do not want to discuss downside scenarios"]),

    # ------------------------------------------------------------------
    # In-group bias
    # ------------------------------------------------------------------
    rec("Hiring a new engineer.", "I will hire Candidate A because they attended my college; I do not need to examine their technical assessment scores.", ["in_group_bias"], ["I will hire Candidate A because they attended my college"]),
    rec("Allocating department budget.", "Our department should get the budget because we understand the company better than the other teams.", ["in_group_bias"], ["Our department should get the budget because we understand the company better"]),
    rec("Choosing a consulting partner.", "I trust the recommendations from my alumni network more than the external consultants' analysis.", ["in_group_bias"], ["I trust the recommendations from my alumni network more"]),
    rec("Selecting a supplier.", "People from our region are more reliable, so I prefer suppliers who share our background.", ["in_group_bias"], ["People from our region are more reliable"]),
    rec("Evaluating team fit.", "The new hire fits our team culture because they went to the same school as most of us.", ["in_group_bias"], ["because they went to the same school as most of us"]),
    rec("Filling a leadership role.", "We should promote from within our group; outsiders will never understand how we work.", ["in_group_bias"], ["We should promote from within our group; outsiders will never understand how we work"]),
    rec("Reviewing a proposal.", "I favor the proposal from my former colleague because I know people like us make sound decisions.", ["in_group_bias"], ["I favor the proposal from my former colleague"]),
    rec("Shortlisting job applicants.", "The candidate from our community deserves the role more than the other applicants, even if the scores are similar.", ["in_group_bias"], ["The candidate from our community deserves the role more"]),
    rec("Comparing division plans.", "Our team's ideas are better than those from the other division because we share the same values.", ["in_group_bias"], ["Our team's ideas are better than those from the other division"]),
    rec("Choosing a vendor.", "I would rather work with a vendor from our network than evaluate an unfamiliar company on the same criteria.", ["in_group_bias"], ["I would rather work with a vendor from our network"]),
    rec("Forming a review committee.", "The committee should include only people from our professional circle; they will be more objective.", ["in_group_bias"], ["The committee should include only people from our professional circle"]),
    rec("Weighing customer feedback.", "I give more weight to feedback from my close group than to the broader survey.", ["in_group_bias"], ["I give more weight to feedback from my close group"]),
    rec("Assessing cultural fit.", "The applicant is a good fit because they remind me of the people who already work here.", ["in_group_bias"], ["because they remind me of the people who already work here"]),
    rec("Renewing a service contract.", "We should keep the contract with our long-time partner; an outsider would not fit our way of doing things.", ["in_group_bias"], ["an outsider would not fit our way of doing things"]),
    rec("Choosing between team proposals.", "The people in my team are more competent than the rest of the organization, so their plan should win.", ["in_group_bias"], ["The people in my team are more competent than the rest of the organization"]),

    # ------------------------------------------------------------------
    # Sunk-cost fallacy
    # ------------------------------------------------------------------
    rec("Reviewing an underperforming project.", "We have already spent two million dollars on this project, so we should keep going even though the forecast is now negative.", ["sunk_cost_fallacy"], ["We have already spent two million dollars on this project, so we should keep going"]),
    rec("Reconsidering a career change.", "I have invested three years in this career path, so I cannot change direction even if I no longer enjoy it.", ["sunk_cost_fallacy"], ["I have invested three years in this career path, so I cannot change direction"]),
    rec("Deciding whether to finish a software build.", "We should finish the software build because of the time the team has already put in, not because it will deliver value.", ["sunk_cost_fallacy"], ["because of the time the team has already put in"]),
    rec("Closing a loss-making factory.", "The factory has been running at a loss for a year, but we keep it open because we paid for the equipment.", ["sunk_cost_fallacy"], ["we keep it open because we paid for the equipment"]),
    rec("Attending a booked event.", "I have already bought the tickets, so I will attend the event even though I am now sick.", ["sunk_cost_fallacy"], ["I have already bought the tickets, so I will attend the event"]),
    rec("Cancelling a marketing campaign.", "We cannot cancel the marketing campaign because we have already paid the agency for the first phase.", ["sunk_cost_fallacy"], ["we have already paid the agency for the first phase"]),
    rec("Shipping a feature nobody wants.", "The team has worked on this feature for months, so we should ship it even if customers no longer want it.", ["sunk_cost_fallacy"], ["we should ship it even if customers no longer want it"]),
    rec("Finishing an unhelpful book.", "I will keep reading this book because I have already read half of it, even though it is not useful.", ["sunk_cost_fallacy"], ["because I have already read half of it"]),
    rec("Reassessing an acquisition.", "We have spent too much on the acquisition to walk away now, regardless of the new due diligence findings.", ["sunk_cost_fallacy"], ["We have spent too much on the acquisition to walk away now"]),
    rec("Leaving an office lease.", "The lease has two years left, so we should stay in the office even though the team has outgrown it.", ["sunk_cost_fallacy"], ["we should stay in the office even though the team has outgrown it"]),
    rec("Switching suppliers.", "I have put so much effort into this relationship with the supplier that switching now would waste all of it.", ["sunk_cost_fallacy"], ["switching now would waste all of it"]),
    rec("Retiring an outdated training program.", "Because we already paid for the training program, we should require employees to use it even though it is outdated.", ["sunk_cost_fallacy"], ["Because we already paid for the training program"]),
    rec("Ending a research program.", "We should continue the research program because of the grants already spent, even if the expected results are weak.", ["sunk_cost_fallacy"], ["because of the grants already spent"]),
    rec("Stopping a renovation.", "I cannot stop the renovation now; we have already torn down the kitchen.", ["sunk_cost_fallacy"], ["we have already torn down the kitchen"]),
    rec("Exiting a market.", "The company has invested heavily in this market, so exiting would mean admitting the earlier spending was wasted.", ["sunk_cost_fallacy"], ["exiting would mean admitting the earlier spending was wasted"]),

    # ------------------------------------------------------------------
    # No clear bias (balanced / criteria-based reasoning)
    # ------------------------------------------------------------------
    rec("Selecting a vendor.", "We compared three vendors on cost, reliability, and support. The scores were close, so we are running a pilot before deciding.", ["no_clear_bias"], []),
    rec("Reviewing customer feedback.", "I reviewed both the positive and negative customer feedback, and the evidence is mixed. We need more data before choosing.", ["no_clear_bias"], []),
    rec("Forecasting demand.", "The forecast has a wide range because demand is uncertain. We will revisit the decision after the next quarter.", ["no_clear_bias"], []),
    rec("Choosing between two strategies.", "I have no strong preference yet. The options have different trade-offs, and I want to check the assumptions with the finance team.", ["no_clear_bias"], []),
    rec("Hiring a finalist.", "The candidate met the technical bar and communicated clearly. We will compare the finalists using the same scorecard.", ["no_clear_bias"], []),
    rec("Ranking proposals.", "We set criteria in advance and evaluated each proposal against them. The leading option scored highest on the weighted matrix.", ["no_clear_bias"], []),
    rec("Deciding on a new process.", "The data does not clearly favor either approach. I am comfortable waiting for the pilot results.", ["no_clear_bias"], []),
    rec("Estimating market size.", "I may be wrong about the market size, so we should validate the estimate with independent research.", ["no_clear_bias"], []),
    rec("Approving a launch.", "We considered the downside scenario and have a contingency plan if demand is lower than expected.", ["no_clear_bias"], []),
    rec("Deciding whether to continue.", "The decision will be based on the expected future cash flows, not on what we have already spent.", ["no_clear_bias"], []),
    rec("Reviewing an analysis.", "We asked a colleague outside the team to review the analysis and challenge our assumptions.", ["no_clear_bias"], []),
    rec("Reporting a tentative finding.", "The evidence is limited, so I would describe this as a tentative conclusion rather than a certainty.", ["no_clear_bias"], []),
    rec("Testing two options.", "We will test both options on a small scale and compare the results before committing.", ["no_clear_bias"], []),
    rec("Handling team disagreement.", "The team disagreed, so we listed the key uncertainties and assigned someone to investigate each one.", ["no_clear_bias"], []),
    rec("Checking for one-sided evidence.", "I want to avoid choosing only the information that supports my initial view, so I asked for the contrary evidence.", ["no_clear_bias"], []),
    rec("Revising an initial estimate.", "The initial number was only a starting point; we adjusted it after reviewing the market data.", ["no_clear_bias"], []),
    rec("Deciding on next steps.", "The previous investment is irrelevant to the next step; we should decide based on future returns.", ["no_clear_bias"], []),
    rec("Evaluating candidates.", "We should apply the same criteria to every candidate and document the reasons for the final choice.", ["no_clear_bias"], []),

    # ------------------------------------------------------------------
    # Multi-label examples
    # ------------------------------------------------------------------
    rec("Deciding on a full launch.", "The pilot confirms our original hypothesis, so I am certain the full launch will succeed; I have not looked at the cases where it failed.", ["confirmation_bias", "overconfidence_bias"], ["The pilot confirms our original hypothesis", "I am certain the full launch will succeed"]),
    rec("Reviewing a struggling project.", "We have already spent three million dollars, and the reports that support the project are the only ones I trust, so we should continue.", ["sunk_cost_fallacy", "confirmation_bias"], ["We have already spent three million dollars", "the reports that support the project are the only ones I trust"]),
    rec("Forecasting next quarter.", "The first estimate was 15 percent, and I am absolutely sure the final result will be exactly that.", ["anchoring_bias", "overconfidence_bias"], ["The first estimate was 15 percent", "I am absolutely sure the final result will be exactly that"]),
    rec("Hiring for a new role.", "I will hire the candidate from my alumni network because the last two people from that group worked out well, and I do not need to compare the other applicants.", ["in_group_bias", "availability_heuristic"], ["I will hire the candidate from my alumni network", "the last two people from that group worked out well"]),
    rec("Assessing fraud risk.", "I have seen three news stories about fraud, so I know the risk is high and no further analysis is needed.", ["availability_heuristic", "overconfidence_bias"], ["I have seen three news stories about fraud", "no further analysis is needed"]),
    rec("Sizing a market.", "The first report said the market was one billion dollars, and I only read the later reports that confirmed that number.", ["anchoring_bias", "confirmation_bias"], ["The first report said the market was one billion dollars", "I only read the later reports that confirmed that number"]),
    rec("Approving the next phase.", "We have invested too much to stop now, and I am certain the next phase will definitely pay off.", ["sunk_cost_fallacy", "overconfidence_bias"], ["We have invested too much to stop now", "I am certain the next phase will definitely pay off"]),
    rec("Reviewing a team plan.", "Our team's plan is obviously better, and I only want to hear feedback from people inside the team.", ["in_group_bias", "confirmation_bias"], ["Our team's plan is obviously better", "I only want to hear feedback from people inside the team"]),

    # ------------------------------------------------------------------
    # Insufficient context (rule-based outcome, not model labels)
    # ------------------------------------------------------------------
    rec("Making a quick choice.", "I think it is fine.", ["insufficient_context"], []),
    rec("Choosing an option.", "Let's go with option A.", ["insufficient_context"], []),
    rec("Reviewing a decision.", "The decision seems obvious.", ["insufficient_context"], []),
    rec("Approving next steps.", "We should do it.", ["insufficient_context"], []),
    rec("Picking a proposal.", "I prefer the first one.", ["insufficient_context"], []),
    rec("Selecting a direction.", "This is the best choice.", ["insufficient_context"], []),
    rec("Planning the next meeting.", "No idea yet.", ["insufficient_context"], []),
    rec("Scheduling a decision.", "Maybe we can decide later.", ["insufficient_context"], []),
    rec("Choosing a design.", "I like this option.", ["insufficient_context"], []),
    rec("Confirming a plan.", "Proceed as planned.", ["insufficient_context"], []),
    rec("Reviewing a report.", "The numbers look good.", ["insufficient_context"], []),
    rec("Handling an issue.", "We will figure it out.", ["insufficient_context"], []),
]


def stable_rng(key: str) -> random.Random:
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]
    return random.Random(int(digest, 16))


def assign_splits(records: list[dict]) -> None:
    groups: dict[str, list[dict]] = defaultdict(list)
    for item in records:
        primary = item["labels"][0]
        groups[primary].append(item)

    for label, items in groups.items():
        rng = stable_rng(label)
        rng.shuffle(items)
        n = len(items)
        if label == "insufficient_context":
            for item in items:
                item["split"] = "test"
            continue
        n_test = max(2, round(n * 0.2))
        n_val = max(2, round(n * 0.2))
        for idx, item in enumerate(items):
            if idx < n_test:
                item["split"] = "test"
            elif idx < n_test + n_val:
                item["split"] = "validation"
            else:
                item["split"] = "train"

    # Ensure each model label has at least two examples in validation and test.
    for split in ("validation", "test"):
        for label in MODEL_LABELS:
            count = sum(
                1
                for item in records
                if item["split"] == split and label in item["labels"]
            )
            while count < 2:
                candidates = []
                for item in records:
                    if item["split"] != "train" or label not in item["labels"]:
                        continue
                    can_move = all(
                        sum(
                            1
                            for other in records
                            if other["split"] == "train" and other_label in other["labels"]
                        )
                        > 4
                        for other_label in item["labels"]
                    )
                    if can_move:
                        candidates.append(item)
                if not candidates:
                    break
                candidates.sort(key=lambda item: (-len(item["labels"]), item["reasoning"]))
                moved = candidates[0]
                moved["split"] = split
                count += 1


def validate(records: list[dict]) -> None:
    seen: set[str] = set()
    for item in records:
        if not item["labels"]:
            raise ValueError("Every record needs at least one label")
        for label in item["labels"]:
            if label not in (*MODEL_LABELS, "insufficient_context"):
                raise ValueError(f"Unknown label: {label}")
        if "insufficient_context" in item["labels"] and len(item["labels"]) > 1:
            raise ValueError("insufficient_context cannot be combined with other labels")
        text = f'{item["scenario"]}\n{item["reasoning"]}'
        for span in item["evidence_spans"]:
            if span not in text:
                raise ValueError(f"Evidence span not found in text: {span!r}")
        if item["reasoning"] in seen:
            raise ValueError(f"Duplicate reasoning text: {item['reasoning']!r}")
        seen.add(item["reasoning"])


def main() -> None:
    validate(RECORDS)
    assign_splits(RECORDS)

    for item in RECORDS:
        item["text"] = f'{item["scenario"]}\n{item["reasoning"]}'
        item["synthetic"] = True

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as handle:
        for index, item in enumerate(RECORDS, start=1):
            ordered = {
                "text": item["text"],
                "scenario": item["scenario"],
                "reasoning": item["reasoning"],
                "labels": item["labels"],
                "evidence_spans": item["evidence_spans"],
                "source": item["source"],
                "source_id": f"{SOURCE}:{index:03d}",
                "group_id": item["scenario"],
                "license": "Synthetic; repository-generated example",
                "annotation_status": "synthetic_hand_authored",
                "split": item["split"],
                "synthetic": True,
            }
            handle.write(json.dumps(ordered, ensure_ascii=True) + "\n")

    counts = Counter(item["split"] for item in RECORDS)
    label_counts: dict[str, dict[str, int]] = {}
    for label in (*MODEL_LABELS, "insufficient_context"):
        label_counts[label] = {
            split: sum(
                1
                for item in RECORDS
                if item["split"] == split and label in item["labels"]
            )
            for split in ("train", "validation", "test")
        }

    for label, values in label_counts.items():
        if label == "insufficient_context":
            continue
        for split in ("train", "validation", "test"):
            if values[split] < 1:
                raise SystemExit(f"Label {label} missing from split {split}: {values}")

    manifest = {
        "name": "BiasLens synthetic development dataset",
        "version": "1.1.0",
        "synthetic": True,
        "source": SOURCE,
        "license": "Synthetic; created for this repository (no external data copied)",
        "n_records": len(RECORDS),
        "split_counts": dict(counts),
        "label_counts": label_counts,
        "provenance_fields": [
            "source_id",
            "group_id",
            "license",
            "annotation_status",
            "source_row (added by the loader)",
        ],
        "notes": [
            "Hand-authored illustrative examples for pipeline verification only.",
            "Not representative of real users or real-world base rates.",
            "Metrics computed on this dataset must always be labeled synthetic.",
            "insufficient_context is a rule-based outcome and is excluded from supervised training/evaluation.",
            "no_clear_bias is an outcome label; its examples are used as all-negative training examples.",
        ],
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(RECORDS)} records)")
    print(json.dumps(manifest["split_counts"], indent=2))
    print(json.dumps(label_counts, indent=2))


if __name__ == "__main__":
    main()
