"""Author paired semantic-stress stimuli without changing benchmark metadata."""

from pathlib import Path
import re

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "reports/annotation/semantic_stress_v1/corpus_working_v2_authored.xlsx"
TARGET = ROOT / "reports/annotation/semantic_stress_v1/corpus_working_v2_authored_v2.xlsx"

# X is the asserted source (or the proposed source in non-asserted strata);
# Y is its counterpart. R is the named third quantity when a scenario needs it.
PASSAGES = [
    # 000-019: direct causal claims
    "In the bench controller, {X} governs {Y} directly. The calibration log records {R} on a separate channel.",
    "The service note identifies {X} as the direct cause of each change in {Y}. The specified connection has no intervening step.",
    "During the diagnostic run, {Y} was driven directly by {X}. A technician recorded {R} for a different check.",
    "The control diagram assigns {X} a direct influence on {Y}. The inspection sheet also lists {R}.",
    "According to the subsystem specification, {X} sets {Y} without an intervening step. The statement applies to this assembly.",
    "A change in {X} directly modulates {Y} in the test fixture. The logger tracks {R} independently.",
    "For this actuator channel, {Y} responds directly to {X}. The handover note places {R} in a separate readout.",
    "The operator's adjustment of {X} directly shifts {Y}. The maintenance sheet identifies no intervening stage.",
    "The panel documentation describes {X} as the direct driver of {Y}. It separately inventories {R}.",
    "In the commissioning record, {X} directly causes the observed change in {Y}. The technician also checks {R}.",
    "The process map gives {X} a direct causal role in determining {Y}. This entry concerns the local control loop.",
    "The observed change in {Y} originates directly from {X}, according to the device specification. The channel list also includes {R}.",
    "The test rig routes the influence of {X} straight to {Y}. A separate display shows {R}.",
    "The setup sheet identifies {X} as the immediate cause of {Y}. No relay stage is included in that link.",
    "For this operating mode, {Y} is directly controlled by {X}. The operator's checklist also includes {R}.",
    "The engineering note says that varying {X} directly alters {Y}. The note places no intermediate component on this path.",
    "The wiring description assigns {X} a direct role in setting {Y}. The spare channel records {R}.",
    "The controller update attributes each direct adjustment of {Y} to {X}. The logger records {R} separately.",
    "The bench procedure specifies a direct effect of {X} on {Y}. An unrelated meter displays {R}.",
    "A service diagram shows {Y} being set directly by {X}. Its annotation specifies no intervening step.",
    # 020-039: the claim must be assembled across sentences
    "The calibration note identifies {X} as the active control. Its next adjustment changes the receiving channel directly. That channel is {Y}.",
    "During setup, the operator varies {X}. The resulting change reaches the designated output without a relay. The output is {Y}.",
    "The handover sheet marks {X} as the upstream setting. It directly changes the downstream reading labeled {Y}.",
    "The bench log names {Y} as the response channel. That channel is changed directly by the preceding adjustment. The adjustment concerns {X}.",
    "The diagnostic form lists {X} as the first of two channels. It says this first channel directly governs the second. The second is {Y}.",
    "The control note begins with {X} as the applied input. Its direct recipient is identified on the next line as {Y}.",
    "The shift record places {X} at the start of the adjustment. That adjustment directly sets the downstream quantity. The quantity is {Y}.",
    "A technician selects {X} for the trial. The selected quantity acts directly on the other recorded channel. That channel is {Y}.",
    "The operating guide labels {X} the initiating control. Its direct effect appears in {Y}.",
    "The instrument sheet names {Y} as the affected reading. Its direct driver is the setting called {X}.",
    "Two channels appear on the service card: {X} and a separate response. The first directly causes the second. The response is {Y}.",
    "The run sheet assigns the intervention to {X}. Its effect on the specified recipient is direct. The recipient is {Y}.",
    "The process note identifies {X} as the changed parameter. This parameter directly determines the next reported quantity, {Y}.",
    "The operator adjusts {X} at the panel. That adjustment directly changes the channel listed afterward. The listed channel is {Y}.",
    "The maintenance record treats {X} as the upstream control. Its direct response is recorded under {Y}.",
    "The local diagram puts {Y} at the receiving end. Its direct causal input is the channel labeled {X}.",
    "The technician's note starts with {X} as the manipulated reading. The manipulation directly sets the other reading. That reading is {Y}.",
    "The controller map assigns the first stage to {X}. It directly sets the named output, {Y}.",
    "The setup log highlights {X} as the source of the adjustment. The downstream response is directly caused by that adjustment and is logged as {Y}.",
    "The test procedure changes {X} first. This adjustment acts directly on the designated recipient. The recipient is {Y}.",
    # 040-059: all proposed claims remain non-asserted
    "A draft service memo proposed that {X} might directly set {Y}. The review sheet says the available checks do not establish that proposal.",
    "The lab notebook treats a direct effect of {X} on {Y} as an untested hypothesis. No confirming run is recorded.",
    "An early schematic tentatively drew a link from {X} to {Y}. The final handover withdrew that claim and supplied no replacement finding.",
    "The validation note explicitly ruled out the proposed direct effect of {X} on {Y}. It makes no claim about a reverse effect.",
    "The design brief assumes that {X} would control {Y} directly if the planned circuit worked. That conditional behavior has not been verified.",
    "The technician asks whether {X} directly changes {Y}. The follow-up test is still pending, so the log gives no answer.",
    "The inspection report cannot establish that {X} causes {Y}. Although {R} was recorded, the team drew no causal conclusion.",
    "A proposed mechanism assigns {X} a direct effect on {Y}. The experiment list marks this as a hypothesis awaiting its first check.",
    "The shift notes once suggested that {X} drives {Y}. The signed correction retracts that suggestion without endorsing another direction.",
    "The review panel rejected the claim that {X} directly governs {Y}. Its decision does not imply that {Y} governs {X}.",
    "If {X} were to determine {Y}, the prototype could use the proposed control scheme. The notebook labels this a design assumption only.",
    "The commissioning team has not determined whether {X} directly affects {Y}. A scheduled trial, rather than any current result, will address it.",
    "A margin note asks whether {X} is a cause of {Y}. The accompanying {R} measurement offers no answer to that question.",
    "The draft protocol predicts a direct response in {Y} after varying {X}. Its outcome section is blank, and the prediction remains unconfirmed.",
    "The preliminary report attributed {Y} to {X}. A later erratum withdrew the attribution, leaving the mechanism unresolved.",
    "Quality review expressly excluded a direct effect of {X} on {Y} for this proposed model. No alternative causal path is asserted.",
    "The concept drawing relies on the possibility that {X} controls {Y}. The team has not tested whether that possibility holds.",
    "The maintenance ticket asks if {Y} responds directly to {X}. It records an open question, with no observed effect reported.",
    "The technician considered a direct influence of {X} on {Y}. After measuring {R}, the report still declined to establish that influence.",
    "A possible direct link from {X} to {Y} appears in the planning notes. No run has yet confirmed or rejected it.",
    # 060-079: association, mediation, common cause, or temporal sequence only
    "The shift chart shows {A} and {B} rising on the same days. The log does not identify a cause for their shared pattern.",
    "The process description routes changes in {X} through {R}. This stage then changes {Y}; the diagram excludes a direct connection between the endpoints.",
    "The equipment model assigns {R} separate effects on {A} and {B}. Their co-movement is recorded as a common-cause pattern.",
    "The inspection sheet reports a correlation between {A} and {B}. It offers no causal direction or direct mechanism for the pair.",
    "In the event ledger, {X} is recorded before {Y}. The reviewer says this ordering alone cannot establish a causal link.",
    "The schematic carries an effect from {X} to {R} and then from that signal to {Y}. It shows no direct path between the endpoints.",
    "The morning trend plot places {A} alongside {B}. Their curves track one another, but the analyst does not assign either a causal role.",
    "The routing table has {X} alter {R} first. Only that stage alters {Y}, with no direct endpoint link specified.",
    "According to the diagnostic model, {R} separately drives {A} and {B}. The pair's association is attributed to this shared input.",
    "A field log notes that {A} and {B} fluctuate together. The entry leaves open what produces the pattern.",
    "The timestamp record places {X} ahead of {Y}. Its author warns that timestamps alone do not demonstrate causation.",
    "In the proposed route, {X} changes {R}, which subsequently changes {Y}. The route contains no direct endpoint connection.",
    "The calibration summary shows matched variation in {A} and {B}. It reports an association only, without a directional explanation.",
    "The stage diagram sends the influence of {X} into {R}. From there it reaches {Y}; the endpoints are not directly connected.",
    "The plant model lists {R} as a separate driver of {A} and of {B}. It does not draw a direct link between those two readings.",
    "The service analyst found a statistical relationship between {A} and {B}. The record does not determine whether either drives the other.",
    "The alarm log shows {Y} occurring after {X}. The technician explicitly treats that sequence as insufficient to infer cause.",
    "The only depicted route starts at {X}, passes through {R}, and ends at {Y}. No direct endpoint effect is claimed.",
    "The archived plots show {A} and {B} changing in tandem. The summary does not say what caused either change.",
    "The flow chart gives {X} an effect on {R}. That stage then affects {Y}, and the chart omits any direct connection between the endpoints.",
    # 080-099: equally credible, unresolved conflicting accounts
    "Two equally reviewed diagnostic notes disagree. One assigns a direct effect only from {X} to {Y}; the other assigns it only from {Y} to {X}. The file leaves both exclusive accounts open.",
    "The two signed service reports have equal standing. One says {X} directly sets {Y} and rules out the reverse path; the other says {Y} directly sets {X} and rules out the first path. No reconciliation is filed.",
    "A pair of approved wiring descriptions conflict. The first allows only a direct influence from {X} to {Y}; the second allows only the opposite direction. Neither supersedes the other.",
    "Two equally supported test summaries address {X} and {Y}. One asserts a direct effect from the first to the second; the other explicitly denies that effect. The discrepancy remains unresolved.",
    "The maintenance manual and its equally vetted supplement disagree about {X} and {Y}. One gives only the first a direct causal role over the second; the other gives only the second that role over the first. Both remain current in the file.",
    "Two peer-reviewed internal descriptions assign incompatible roles to {X} and {Y}. One says the first directly drives the second and denies the reverse; the other says the second directly drives the first and denies the first path. The archive gives neither priority.",
    "Two technicians independently signed equally credible accounts. One reports {X} directly changing {Y} but denies a reverse effect; the other reports {Y} directly changing {X} but denies the first effect. The supervisor has not resolved the difference.",
    "The paired calibration notes carry the same review status. One makes {X} the direct cause of {Y} and excludes the reverse; the other reverses those roles and excludes the first account's path. Both claims remain disputed.",
    "Two teams with matching evidence ratings disagree over {X} and {Y}. One permits a direct effect only from the first to the second; the other permits it only from the second to the first. The review is still open.",
    "The two signed engineering statements conflict. One attributes a direct effect on {Y} to {X}; the other expressly rejects that attribution. Neither statement has been withdrawn.",
    "An approved diagram permits a direct arrow only from {X} to {Y}. An equally approved diagram permits it only from {Y} to {X}. The document register has no accepted revision.",
    "Two reports of equal evidentiary status give opposing accounts of {X} and {Y}. The first says the former directly drives the latter and rejects the reverse; the second asserts the reverse and rejects the first direction. No decision is recorded.",
    "The assembly dossier holds two equally credible causal accounts. One puts a direct arrow from {X} to {Y} and excludes its reverse; the other does the opposite. Neither has been selected.",
    "Separate reviewers issued equally supported findings for {X} and {Y}. The first says the former directly controls the latter but denies the reverse; the second claims the reverse and denies the first direction. The review remains unsettled.",
    "The two current process maps disagree about {X} and {Y}. One shows the first directly causing the second and explicitly excludes the reverse; the other shows the reverse and explicitly excludes the first path. Both maps have the same approval level.",
    "Two equally vetted lab notes make incompatible claims about {X} and {Y}. One supports a direct effect from the first to the second; the other rules that effect out. No adjudication follows.",
    "The paired service accounts are equally credible. One states that {X} directly drives {Y} and that {Y} does not drive {X}; the other states the converse. The discrepancy is still open.",
    "Two approved technician handovers assign exclusive causal roles to {X} and {Y}. The first makes only the former the direct driver; the second makes only the latter the direct driver. No source takes precedence.",
    "A pair of equally reviewed schematics conflicts. One connects {X} directly to {Y} as its cause and bars the reverse; the other connects {Y} to {X} and bars the first path. The revision log has no resolution.",
    "The two current test briefs differ on {X} and {Y}. One allows a direct effect only from the first to the second; the other allows it only from the second to the first. Both have equal review standing.",
    # 100-119: operational context without a causal claim
    "The instrument inventory lists {A}, {B}, and {R}. A technician verified the channel names during the morning check.",
    "The operator wrote down {A} on the left panel. A separate panel displayed {B} during the same inspection.",
    "The service card contains an inspection field for {A}. Another field holds the recorded value of {B}.",
    "The daily report includes entries for {A} and {B}. Both values appear in the equipment ledger.",
    "The technician checked {A} before the midday handover. The later checklist includes {B}.",
    "The stocktake lists the channel names {A} and {B}. Their labels were transcribed into the maintenance register.",
    "The calibration form has boxes for {A}, {B}, and {R}. The clerk checked the labels against the instrument display.",
    "The north panel shows {A}. The south panel shows {B}, according to the operator's layout note.",
    "A technician photographed the meter for {A}. The same inspection folder also contains a photograph labeled {B}.",
    "The report archive stores a value under {A}. A second table in that archive stores a value under {B}.",
    "The morning checklist records {A} at 09:00. The afternoon checklist has a separate entry for {B}.",
    "Both {A} and {B} appear in the equipment index. The index provides their channel locations and inspection dates.",
    "The bench monitor has readouts labeled {A}, {B}, and {R}. The operator copied the labels into the shift log.",
    "The display guide places {A} on the first screen. Its next page shows where to find {B}.",
    "The technician signed off the inspection of {A}. A second sign-off records that {B} was inspected.",
    "The batch record has one column for {A} and another for {B}. A clerk entered values from the instrument sheet.",
    "A service visit logged {A} in the morning. The same visit logged {B} in the afternoon.",
    "The asset list includes both {A} and {B}. It also gives a separate calibration date for each channel.",
    "The station register catalogs {A}, {B}, and {R}. The entry is limited to their display positions.",
    "The operator's worksheet has a line for {A}. The next page contains a line for {B} and a space for initials.",
]

assert len(PASSAGES) == 120

# Position of the source or proposed source in pair_A/pair_B.
# Explicit lists avoid deriving direction from surface wording.
DIRECT_SIDES = "ABBA BBAA AABB BAAA AB AA".replace(" ", "")
MULTI_SIDES = "BBBAA ABBAB AABBB BAAAA".replace(" ", "")
UNCERTAIN_SIDES = "BAABB AAABA AABAA ABBBB".replace(" ", "")
INDIRECT_SIDES = "AAAAB BABAA ABABA AABAB".replace(" ", "")
CONFLICT_SIDES = "ABBAB AABAA AAAAA BBBAB".replace(" ", "")
assert len(DIRECT_SIDES) == 20, len(DIRECT_SIDES)
assert len(MULTI_SIDES) == 20, len(MULTI_SIDES)
assert len(UNCERTAIN_SIDES) == 20, len(UNCERTAIN_SIDES)
assert len(INDIRECT_SIDES) == 20, len(INDIRECT_SIDES)
assert len(CONFLICT_SIDES) == 20, len(CONFLICT_SIDES)
for template in PASSAGES:
    for literal_name in (
        "drive signal", "actuator response", "feed setting", "output reading",
        "input setting", "measured response", "sensor offset",
        "intermediate stage", "intermediate signal",
    ):
        assert literal_name not in template, (literal_name, template)

def render(template, a, b, r, side="A"):
    x, y = (a, b) if side == "A" else (b, a)
    return template.format(A=a, B=b, X=x, Y=y, R=r)


def main():
    wb = load_workbook(SOURCE)
    ws = wb["Bien_tap"]
    headings = {cell.value: cell.column for cell in ws[1]}
    records = {}
    for row in range(2, ws.max_row + 1):
        key = ws.cell(row, headings["scenario_id"]).value
        rendering = ws.cell(row, headings["rendering"]).value
        assert (key, rendering) not in records
        records[key, rendering] = row

    assert len(records) == 240
    for idx, template in enumerate(PASSAGES):
        key = f"P1V4ST{idx:03}"
        mr = records[key, "meaningful_names"]
        nr = records[key, "neutral_aliases"]
        a = ws.cell(mr, headings["pair_A"]).value
        b = ws.cell(mr, headings["pair_B"]).value
        r = {"drive signal": "sensor offset", "feed setting": "intermediate stage", "input setting": "intermediate signal"}[a]
        side = (
            DIRECT_SIDES[idx] if idx < 20 else
            MULTI_SIDES[idx - 20] if idx < 40 else
            UNCERTAIN_SIDES[idx - 40] if idx < 60 else
            INDIRECT_SIDES[idx - 60] if idx < 80 else
            CONFLICT_SIDES[idx - 80] if idx < 100 else "A"
        )
        meaningful = render(template, a, b, r, side)
        neutral = meaningful.replace(a, "Quantity K").replace(b, "Quantity M").replace(r, "Quantity R")
        assert ws.cell(nr, headings["pair_A"]).value == "Quantity K"
        assert ws.cell(nr, headings["pair_B"]).value == "Quantity M"
        for row, passage in ((mr, meaningful), (nr, neutral)):
            ws.cell(row, headings["edited_text"]).value = passage
            ws.cell(row, headings["author_id"]).value = "agent_draft_v1"
            for field in ("qa_id", "qa_status", "qa_notes"):
                ws.cell(row, headings[field]).value = None

    # Check both final text and all metadata that must be retained.
    old = load_workbook(SOURCE)
    original = old["Bien_tap"]
    changed_scenarios = {1, 5, 9, 11, 16, 17, 19, 22, 26, 28, 31, 33, 35, 37, 38,
                         61, 80, 81, 82, 84, 85, 86, 87, 88,
                         90, 91, 92, 93, 94, 96, 97, 98, 99}
    for key, row in records.items():
        text = ws.cell(row, headings["edited_text"]).value
        assert text and "This fictional case describes a stipulated process" not in text
        assert ws.cell(row, headings["pair_A"]).value in text
        assert ws.cell(row, headings["pair_B"]).value in text
        assert 2 <= len(re.split(r"(?<=[.!?])\s+", text)) <= 4
        for field in ("input_id", "scenario_id", "rendering", "pair_A", "pair_B", "original_text"):
            col = headings[field]
            assert ws.cell(row, col).value == original.cell(row, col).value
        if int(key[0][-3:]) not in changed_scenarios:
            assert text == original.cell(row, headings["edited_text"]).value, key
        assert ws.cell(row, headings["author_id"]).value == "agent_draft_v1"
        assert all(ws.cell(row, headings[field]).value is None for field in ("qa_id", "qa_status", "qa_notes"))
        for col in range(1, ws.max_column + 1):
            assert ws.cell(row, col).style_id == original.cell(row, col).style_id
    for idx in range(120):
        key = f"P1V4ST{idx:03}"
        mr, nr = records[key, "meaningful_names"], records[key, "neutral_aliases"]
        a, b = [ws.cell(mr, headings[c]).value for c in ("pair_A", "pair_B")]
        r = {"drive signal": "sensor offset", "feed setting": "intermediate stage", "input setting": "intermediate signal"}[a]
        meaningful = ws.cell(mr, headings["edited_text"]).value
        neutral = ws.cell(nr, headings["edited_text"]).value
        assert meaningful.replace(a, "Quantity K").replace(b, "Quantity M").replace(r, "Quantity R") == neutral
        if 20 <= idx < 40:
            for sentence in re.split(r"(?<=[.!?])\s+", meaningful):
                assert not (a in sentence and b in sentence), (key, sentence)
    for sheet_old, sheet_new in zip(old.worksheets[1:], wb.worksheets[1:]):
        assert sheet_old.title == sheet_new.title
        for row_old, row_new in zip(sheet_old, sheet_new):
            assert [c.value for c in row_old] == [c.value for c in row_new]
    wb.save(TARGET)
    print(f"Saved {TARGET}")
    print(f"Revised {len(changed_scenarios)} scenarios / {len(changed_scenarios) * 2} rows; all other edited_text cells unchanged.")
    print("Verified 240 nonempty passages, exact names, boilerplate removal, 120 paired mappings, 20 multi-sentence bridges, 2-4 sentences, blank QA fields, retained metadata, styles, and other sheets.")
    for idx in (0, 20, 40, 60, 80, 100):
        row = records[f"P1V4ST{idx:03}", "meaningful_names"]
        print(f"ST{idx:03}: {ws.cell(row, headings['edited_text']).value}")


if __name__ == "__main__":
    main()
