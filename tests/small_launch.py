"""A launch with three requirements and two questions, small enough to follow by hand."""

from request_to_launch import groundwork as g
from request_to_launch import history as h
from request_to_launch import models as m
from request_to_launch.days import Launch

PAGE = m.Source("contract", 759, "Migration 40 units")
DEAL = m.Deal(id="small", title="Document system", customer="City", vendor="Vendor", value="1000.00",
              source_url="https://example.gov/packet.pdf",
              documents=(m.Document("contract", "Contract", "pdf/contract.pdf", 712),))


def line(name, **more):
    return m.Line(name, f"Do {name}", "new_in_contract", f"Passes when {name} works", (), (), (PAGE,), **more)


def row(name, **more):
    base = m.Requirement(id=name, text=f"Deliver {name}", group="Setup", asked=(), promised=(), signed=(PAGE,),
                         trail="new_in_contract", test=f"Passes when {name} works", evidence="A signed test sheet",
                         owner="vendor", due=m.Due(kind="none"))
    return m.replace(base, **more)


def problem(name, **more):
    base = m.Problem(id=name, title=f"{name} is not clear", detail="d", kind="vague", level="before_work", sources=(PAGE,),
                     ask="customer", question=f"What does {name} mean?")
    return m.replace(base, **more)


FINDINGS = m.Findings(
    deal="small", run={}, ground_rules={},
    requirements=(row("R01", ready_by="work_start", problems=("P01",), owner="customer"),
                  row("R02", ready_by="testing", problems=("P02",), depends_on=("R01",),
                      lines=(line("R02.1"), line("R02.2"), line("R02.3"))),
                  row("R03", ready_by="go_live", depends_on=("R02",))),
    problems=(problem("P01"), problem("P02", level="note", ask="vendor")))

HISTORY = h.History(
    about="Written for the tests.",
    label="for the tests",
    summary="A test failed, and the system went live two days late.",
    roles=(h.Role("city", "customer", "City project manager", "Runs it for the city.", "the city project manager"),
           h.Role("vendor", "vendor", "Vendor project manager", "Runs it for the vendor.")),
    steps=(h.Step("kickoff", "2025-09-08", "2025-09-08"), h.Step("work_start", "2025-09-15", "2025-09-15"),
           h.Step("testing", "2025-09-22", "2025-09-24", (h.Move("2025-09-19", "2025-09-24", "A test failed."),)),
           h.Step("go_live", "2025-09-26", "2025-09-30", (h.Move("2025-09-19", "2025-09-30", "A test failed."),)),
           h.Step("closed", "2025-10-10", "2025-10-10")),
    replies=(h.Reply("P01", "2025-09-02", "2025-09-10", "city", "Yes, both of them."),
             h.Reply("P02", "2025-09-02", "2025-09-12", "vendor", "Hours.")),
    jobs=(h.Job("R01", "city", "vendor", "2025-09-08", "2025-09-12", "2025-09-08", (h.Run("2025-09-12", "vendor"),)),
          h.Job("R02", "vendor", "city", "2025-09-15", "2025-09-19", "2025-09-15",
                (h.Run("2025-09-18", "city", failed=("R02.2",)), h.Run("2025-09-23", "city", ("R02.2",))),
                (h.Move("2025-09-19", "2025-09-23", "A test failed."),)),
          h.Job("R03", "vendor", "city", "2025-09-24", "2025-09-26", "2025-09-24", (h.Run("2025-09-29", "city"),))),
    weeks=(h.Week("2025-09-12", "on_plan", "The first requirement passed.", "The kickoff took place."),
           h.Week("2025-09-19", "late", "The go-live moves by two days.", "A test failed."),
           h.Week("2025-09-26", "late", "The final test is running.", "Everything else passed."),
           h.Week("2025-10-03", "live", "The system is live.", "Nothing is open.", calls=4),
           h.Week("2025-10-10", "closed", "The project is closed.", "Nothing is open.", calls=1)),
    go=h.Go("2025-09-29", "city", (h.Condition("Everything passed.", "3 of 3."),)),
    aside=(h.Aside("R02.3", "not_needed", "The city buys no scanner."),),
    defects=(h.Defect("D01", "R02.2", "high", "Files were missing.", "The export stopped.", "It ran again.", "vendor"),),
    changes=(h.Change("C01", "2025-09-19", "vendor", "Two more hours.", "approved", "2025-09-22", "city",
                      "The records matter.", "300.00", "Amendment 1"),),
    budget="1500.00", price="1000.00",
    invoices=(h.Invoice("2025-09-30", "2025-10-08", (h.Charge("Work", "10", "100.00"), h.Charge("Data", "2", "150.00"))),),
    data_move=h.DataMove("2025-09-15", "2025-09-18", "2025-09-23", 1, (h.Load("Clerk", 100, 5, 20, 90, 99, 10, 3, 1),)),
    moments=(h.Moment("2025-09-18", "R02", "A test fails, so the go-live moves by two days."),),
    start=g.Start(("The old system is hard to use.", "Its support has ended."),
                  (g.Goal("Every record moves.", "Count them.", "104 of 105 arrived."),),
                  ("Every record of the clerk",), ("Paper",)),
    process=g.Process("Permit approval", "The clerk approves every permit.",
                      (g.Act("Clerk", "Prints the form", 2), g.Act("Manager", "Signs it", 4),
                       g.Act("Clerk", "Files the paper")),
                      (g.Act("Clerk", "Files the form", 1), g.Act("Manager", "Approves it on screen", 1)),
                      (g.Follow("Nobody knows where a permit is.", ("R02",), "The screen shows its step."),),
                      "It took 2 business days on average.",
                      (g.Settled("How long a permit may wait", "The clerk wanted one day and the manager five.", "Two days.",
                                 "city", "2025-09-11"),)),
    design=g.Design("It was approved in September.", ("R02",), ("One folder for each department",),
                    (g.Kind("Permit", "Clerk", "number, address", "10 years"),),
                    "There are 12 types, and this is one of them.",
                    ("Own folder", "Settings"), (g.Right("Full license", "The clerk", ("Read and change", "Nothing")),),
                    (g.Flow("Permit approval", "A form comes in", "Clerk, Manager", "The permit is filed"),),
                    ("New permit",)),
    cutover=g.Cutover("The switch took one evening.", ("R03",), "2025-09-12", "2025-09-29", (g.Late("Clerk", 5, 5),), 2, 0,
                      (g.Slot("2025-09-29", "5 PM", "vendor", "Close the old system.", "Done."),
                       g.Slot("2025-09-30", "8 AM", "city", "Start work.", "It works.")),
                      (g.WayBack("September 30, noon", "The counts don't match.", "The old system opens again."),), "city",
                      (g.Session("2025-09-25", "Administrators", 2, 1, "Rights"),),
                      (g.News("2025-09-26", "Everybody", "city", "The old system closes on Monday."),)))

LAUNCH = Launch(DEAL, FINDINGS, HISTORY)


def with_idle_question():
    """The same launch with a question before the go-live that no requirement waits for."""
    findings = m.replace(FINDINGS, problems=(*FINDINGS.problems, problem("P03", level="before_launch")))
    reply = h.Reply("P03", "2025-09-02", "2025-09-17", "city", "Both.")
    return Launch(DEAL, findings, m.replace(HISTORY, replies=(*HISTORY.replies, reply)))


def changed(**more):
    """The same launch with a part of its history replaced."""
    return Launch(DEAL, FINDINGS, m.replace(HISTORY, **more))


def job(name, **more):
    """All jobs, one of them changed."""
    return tuple(m.replace(one, **more) if one.id == name else one for one in HISTORY.jobs)
