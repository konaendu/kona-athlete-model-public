// The planner only receives the bundled fictional fixture. Imports render in a separate view.
(() => {
  const data = JSON.parse(document.getElementById("season-fixture").textContent);
  const root = document.querySelector("#planner");
  const get = selector => root.querySelector(selector);
  const set = (selector, value) => { get(selector).textContent = value; };
  const hours = minutes => {
    if (minutes == null) return "No log";
    const n = Math.round(minutes);
    return [n >= 60 ? Math.floor(n / 60) + " h" : "", n % 60 ? n % 60 + " min" : ""].filter(Boolean).join(" ") || "0 min";
  };
  const date = (value, year = false) => new Date(value + "T12:00:00Z").toLocaleDateString("en-GB",
    {day:"numeric", month:"short", year: year ? "numeric" : undefined, timeZone:"UTC"});
  const sports = {swim:"Swim", bike:"Bike", run:"Run"};
  const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const [base, extra] = data.paths;
  const checkin = base.weeks.find(w => w.start <= data.asOf && w.end >= data.asOf).week;
  const latest = base.weeks[checkin-1].latest;
  set("#latest-test", latest ? "Coach checkpoint · " + date(latest.date,true) : "Coach checkpoint");
  set("#latest-gap", latest ? latest.change + " s/km" : "Unavailable");
  set("#gap-direction", latest ? " slower" : "");
  set("#gap-note", latest ? Math.max(0, latest.change - data.goal) + " s/km above the target · Timed laps" : "No matched test");
  let selected = checkin;
  let pathIndex = 0;

  function raceEvidence() {
    const cases = data.race_examples;
    const context = get("#forecast-context"), goal = get("#forecast-goal");
    cases.forEach((item,i) => context.add(new Option(item.label,String(i))));
    for (const label of Object.keys(cases[0].goals)) goal.add(new Option(label,label));
    function showGoal() {
      const copy = cases[Number(context.value)].goals[goal.value];
      set("#goal-answer",copy.statement);
      set("#goal-gap",copy.difference);
    }
    function showReview() {
      const report = cases[Number(context.value)].review;
      const last = report.last_comparable;
      const prior = last ? `Last comparable finish · ${Math.floor(last.finish/60)}:${String(last.finish%60).padStart(2,"0")} on ${date(last.date,true)}. ${last.source}. This is a historical observation.`
        : report.exclusions.join(" ") || "No comparable race record available.";
      set("#past-result",prior);
      set("#forecast-next",report.next_step);
      const table = get("#forecast-output tbody");
      table.replaceChildren();
      for (const scenario of report.scenarios) {
        const row = table.insertRow();
        const heading = document.createElement("th");
        heading.scope = "row";
        heading.textContent = scenario.name;
        row.append(heading);
        row.insertCell().textContent = scenario.provenance;
        for (const [name,value] of [["Finish",scenario.finish],["Swim",scenario.splits.swim],
                                        ["Bike",scenario.splits.bike],["Run",scenario.splits.run]]) {
          const cell = row.insertCell();
          cell.dataset.estimate = name;
          if (value == null) cell.setAttribute("aria-label",name+" unavailable");
          else cell.textContent = hours(value);
        }
      }
      const entries = report.weeks.map(w => {
        const p = document.createElement("p");
        p.textContent = date(w.date,true)+" · "+hours(w.available)+" available · "+
          (w.completed == null ? "Log missing" : hours(w.completed)+" recorded")+" · "+w.source;
        return p;
      });
      get("#time-sample").replaceChildren(...entries);
      if (!entries.length) set("#time-sample","No dated training records.");
      showGoal();
    }
    context.onchange = showReview;
    goal.onchange = showGoal;
    showReview();
  }
  raceEvidence();

  function drawFriday() {
    const f = data.friday;
    if (!f) {
      set("#friday-status", "No dated, confirmed availability. Ask Maya before drafting.");
      return;
    }
    const booked = f.changes.reduce((sum,r)=>sum+r.before,0);
    const revision = f.changes.reduce((sum,r)=>sum+r.after,0);
    set("#friday-status", `${hours(f.completed)} logged so far this week against ${hours(f.selected)} selected. Next week’s ${hours(booked)} plan would become ${hours(revision)}. ${f.state}.`);
    const message = document.createElement("p");
    message.textContent = [f.context.source, date(f.context.date,true), ...f.context.evidence, ...f.context.unresolved].join(" · ");
    const list = document.createElement("ul");
    list.className = "draft-days";
    for (let i=0;i<7;i++) {
      const rows = f.changes.filter(row => row.day===i);
      const item = document.createElement("li");
      const label = document.createElement("b");
      const day = new Date(f.week + "T12:00:00Z");
      day.setUTCDate(day.getUTCDate()+i);
      label.textContent = days[i] + " " + date(day.toISOString().slice(0,10));
      const diff = document.createElement("span");
      const intent = document.createElement("span");
      if (rows.some(row=>row.before!==row.after)) item.className="changed";
      diff.textContent = rows.map(row =>
        sports[row.sport]+" "+hours(row.before)+(row.before === row.after ? " · unchanged" : " → "+hours(row.after))).join(" / ") || "Rest · unchanged";
      intent.textContent = rows.map(row => row.purpose).join(" ") || "Protect the day off.";
      item.append(label,diff,intent);
      list.append(item);
    }
    get("#friday-preview").replaceChildren(message,list);
  }
  function showSources() {
    const [incomplete,unmatched,matched,active] = base.weeks.slice(21,25);
    const previous = incomplete.latest;
    const missed = unmatched.sessions.find(s=>s.day===5 && s.sport==="bike");
    set("#exposure", `Week 22 has a missing run log. On 28 Nov the ride was ${missed.actual} instead of ${missed.planned} minutes, so that test was excluded. Matched run slowdown was ${previous.change} s/km on ${date(previous.date)} and ${matched.latest.change} s/km on ${date(matched.latest.date)}. Both tests came before the shift. This week’s proposed change removes ${active.selected-active.total} bike minutes. That changes available training time. We have no later test showing a fitness change.`);
    set("#traces", `23 Jun – 11 Dec 2026 · ${data.audit.recordings} fictional recordings in seconds. One duplicate copy removed. One run log missing. Restricted third-party details withheld.`);
  }
  drawFriday();
  showSources();

  function decision(w, athlete) {
    if (w.cap.reported && w.choice === "Adapt") {
      return athlete
        ? ["Confirm Saturday with your coach", "You reported a two-hour window. Your three-hour ride is still on the plan. Ask your coach to review it before you ride."]
        : ["Adapt · Review Saturday’s ride", w.cap.note + " The selected 3 h ride exceeds her 2 h window. Discuss a 2 h ride and leave the other days alone. Approval pending."];
    }
    if (!athlete) return [w.choice, w.reason];
    if (w.choice === "Coach review") return ["Confirm Wednesday with your coach", "Your 30-minute window is recorded. The current ride is pending review."];
    if (w.missing) return ["Check your log", "Tell your coach whether the missing session happened."];
    if (w.choice === "Retest") return ["Repeat the check with your coach", "Keep the bike setup and run loop the same so the two runs can be compared."];
    if (w.kind === "Race") return ["Race week", "Check the race plan with your coach. Sunday is reserved for the event."];
    return [w.choice === "Keep" ? "Week reviewed" : "Preview with your coach", w.choice === "Keep" ? "All planned sessions have a log." : "Confirm the sessions before you change anything."];
  }

  function drawTimeline(path, w, b, athlete) {
    const group = path.weeks.slice(b.first - 1, b.last);
    const minutes = v => athlete ? v.selected : v.total;
    const volumes = group.map(minutes);
    const label = athlete ? "planned" : "draft";
    set("#volume-label", athlete ? "Plan hours" : "Draft hours");
    const total = volumes.reduce((s, x) => s + x, 0);
    set("#phase-summary", `${b.name} · ${hours(total / group.length)} average · ${hours(Math.max(...volumes))} largest week`);
    set("#phase-dates", `${date(group[0].start)} – ${date(group.at(-1).end)} · ${group.length} weeks`);
    const conditional = pathIndex === 1;
    const note = conditional
      ? `Coach scenario only. One more hour on ${extra.conditional} Saturdays from January through May allows longer easy rides. Maya has not agreed to the extra time. The effect on performance is unknown.`
      : "The draft fits Maya’s time, including travel and shifts. We can’t estimate how many hours would achieve her goal.";
    set("#path-note", athlete ? "Use the blocks to explore your year. Check future sessions with your coach." : note);
    set("#week-peak", `W${w.week} · ${hours(minutes(w))} ${label}`);
    root.querySelectorAll("[data-path]").forEach(el => el.setAttribute("aria-pressed", Number(el.dataset.path) === pathIndex));
    root.querySelectorAll("[data-phase]").forEach(el => el.setAttribute("aria-pressed", Number(el.dataset.phase) === w.block));
    const ceiling = Math.max(extra.peak, ...path.weeks.map(v => v.completed || 0));
    get(".week-bars").innerHTML = path.weeks.map(v =>
      `<i class="${v.week === selected ? "selected" : ""}" style="height:${100*minutes(v)/ceiling}%">
       <em style="height:${100*(v.completed || 0)/minutes(v)}%"></em></i>`).join("");
    get("#week-slider").value = selected;
    get("#week-slider").setAttribute("aria-valuetext", `Week ${selected}, ${date(w.start,true)}, ${b.name}, ${hours(minutes(w))} ${label}`);
  }

  function calendar(w, athlete) {
    get(".week-grid").innerHTML = days.map((day, i) => {
      const when = new Date(w.start + "T12:00:00Z");
      when.setUTCDate(when.getUTCDate()+i);
      const iso = when.toISOString().slice(0,10);
      const sessions = w.sessions.filter(s => s.day === i);
      let body = sessions.map(s => {
        const changed = s.planned !== s.minutes;
        const done = s.actual != null ? "Logged " + hours(s.actual) :
          iso <= data.asOf ? "Log missing" : (changed ? "Under review" : "Upcoming");
        const proposal = changed && !athlete ? `<span class="revision">Draft ${hours(s.minutes)}</span>` : "";
        return `<div class="sport ${s.sport}"><strong>${sports[s.sport]} · ${hours(s.planned)}</strong>
          <span>${s.label}${s.hard ? " · Hard" : ""}</span>${proposal}<span class="log">${done}</span></div>`;
      }).join("");
      if (!body) body = iso === data.race ? "<strong>A race · 70.3</strong>" :
        (w.kind === "Travel" && [4,5].includes(i)) ? "Travel · Off" : "Rest";
      return `<div role="listitem" class="day-box ${iso === data.asOf ? "asof" : ""}"><b>${day} ${when.getUTCDate()}</b><div>${body}</div></div>`;
    }).join("");
    const inPast = w.end < data.asOf;
    const logged = w.completed === null ? (w.start > data.asOf ? "Not due" : "Unavailable") : hours(w.completed);
    const items = [["Selected plan", hours(w.selected)],["Logged", logged],
      [w.current.length ? "Confirmed time" : "Available", hours(base.weeks[w.week-1].cap.total)]];
    if (!athlete) items.push([w.current.length ? "If confirmed" : "Coach draft", hours(w.total)]);
    get(".weekly-data").innerHTML = items.map(([label, text]) => `<div>${label}<b>${text}</b></div>`).join("");
    const planned = athlete ? w.sessions.map(s => ({...s, minutes:s.planned})) : w.sessions;
    const sportTotals = Object.keys(sports).map(key => {
      const total = planned.filter(s => s.sport === key).reduce((sum,s) => sum + s.minutes,0);
      return `<span>${sports[key]} <b>${hours(total)}</b></span>`;
    });
    get("#allocation").innerHTML = `<b>${athlete ? "Plan" : "Draft"}</b>${sportTotals.join("")}<span>Hard days <b>${w.hard} of ${w.cap.hard}</b></span>`;
    const availability = w.current.length ? "The longer Saturday exceeds Maya’s current time." :
      `Saturday window ${hours(w.cap.saturday)}. Availability reported ${date(w.cap.source, true)}.`;
    const coverage = w.missing ? "Missing log. Completion unknown." : inPast ? "All sessions have logs." :
      w.start > data.asOf ? "No sessions due yet." : `${w.logged} of ${w.sessions.length} sessions logged so far.`;
    set("#week-notes", w.kind === "Race" ? "Sunday is reserved for racing. Training hours exclude the event. The race counts as one hard day." :
      [coverage, availability, w.cap.reported ? "This report applies only to this week." : w.cap.note].join(" "));
  }

  function evidence(w, b, athlete) {
    const test = w.latest;
    const next = w.next_check ? `Next matched check · ${date(w.next_check,true)}. Use the same 90-minute ride and 30-minute run.` :
      (w.kind === "Race" ? "Next · Review race execution together after the event." : `Next · Confirm the race routine before ${date(data.race,true)}.`);
    set("#next", next);
    let check = "No checkpoint due this week.";
    if (w.due) {
      if (w.due > data.asOf) check = `Coach checkpoint on ${date(w.due)} · Aim for at most ${data.goal} s/km of slowdown. No result yet.`;
      else if (!w.point || w.point.reason) check = "Checkpoint unavailable. Repeat the same setup.";
      else check = `Matched check on ${date(w.due)} · ${w.point.change} s/km slower against the coach’s ${data.goal} s/km target.`;
    }
    set("#coach-check", athlete ? "Why this week · " + b.athlete : check + (w.due ? " No calibrated projection." : ""));
    if (athlete) return;
    set("#reason-tag", `${b.name} · Weeks ${b.first}–${b.last} · Coach hypothesis`);
    const facts = test ? `${date(test.date,true)} · ${test.change} s/km slower. ${test.source} (${test.source_type}). ${test.protocol}` : "No matched test available.";
    const fields = [["Working hypothesis", b.hypothesis], ["Latest matched evidence", facts],
      ["Another explanation", b.alternative], ["What to practise", b.stimulus],
      ["What to look for", b.signal], ["When to switch", b.switch]];
    get("#review").innerHTML = fields.map(([title,text]) => `<div><dt>${title}</dt><dd>${text}</dd></div>`).join("");
    const a = data.audit;
    const history = data.tests.filter(t => t.known_on <= w.end).map(t =>
      `<li>${date(t.date,true)} · ${t.source_type} · ${t.reason ? "Excluded. " + t.reason : t.change + " s/km slowdown"}</li>`).join("");
    get("#source-data").innerHTML = `<p><b>Tests available by the end of this week</b> · Analyzer JSON · Timed first and last 10 minutes.</p>
      <ul>${history}</ul><p><b>Full sample as of ${date(data.asOf,true)}</b> · ${a.imported} activity rows, ${a.duplicates} duplicate copy,
      ${a.recordings} distinct recordings, ${a.missing} missing log (W22), ${a.excluded} incompatible test (W23).</p>
      <p>Garmin seconds and TrainingPeaks minutes are converted to seconds before matching by recording ID.
      The calendar shows local dates and minutes. A missing log says nothing about whether Maya trained.</p>`;
  }

  function draw(announce = true) {
    const athlete = root.dataset.role === "athlete";
    const path = data.paths[pathIndex];
    const w = path.weeks[selected-1], b = data.blocks[w.block];
    drawTimeline(path,w,b,athlete);
    set("#week-number", `Week ${w.week} · ${w.kind}`);
    set("#week-title", `${date(w.start)} – ${date(w.end,true)}`);
    get("#choose-week").value = selected;
    get("#earlier").disabled = selected === 1;
    get("#later").disabled = selected === path.weeks.length;
    const [title, reason] = decision(w,athlete);
    get(".week-decision").classList.toggle("neutral", !["Adapt", "Confirm time", "Check records"].includes(w.choice));
    set("#choice", title); set("#why", reason);
    const weeklyLimit = base.weeks[selected-1].cap.total;
    const review = w.choice === "Adapt" ? "Saturday shift" : title;
    set("#week-preview", date(w.start) + " · " + review + " · " + hours(w.current.length ? w.total : w.selected) +
      (w.current.length ? " proposed, " : " planned, ") + hours(weeklyLimit) + " available");
    calendar(w,athlete);
    evidence(w,b,athlete);
    if (announce) set("[role=status]", `${root.dataset.role} view. ${pathIndex ? "Longer Saturday scenario." : "Current schedule."} Week ${w.week}, ${date(w.start,true)}. ${hours(athlete ? w.selected : w.total)} ${athlete ? "planned" : "draft"}. ${title}. ${reason}`);
  }

  for (const [i,path] of data.paths.entries()) {
    set(i ? "#path-extra" : "#path-base", `${hours(path.peak)} peak · ${hours(path.minutes / 52)} average${i ? " · " + extra.conditional + " longer rides" : ""}`);
  }
  get("#choose-week").innerHTML = base.weeks.map(w => `<option value="${w.week}">W${w.week} · ${date(w.start)}</option>`).join("");
  const milestones = base.weeks.filter(w => w.due || w.cap.note || ["Recovery","Race"].includes(w.kind));
  get("#milestones").innerHTML = milestones.map(w => {
    const name = w.cap.reported ? "Work shift" : w.due ? "Retest" : w.kind;
    const when = w.due || (w.kind === "Race" ? data.race : w.start);
    return `<button type="button" data-week="${w.week}">W${w.week} · ${name}<span>${date(when,true)}</span></button>`;
  }).join("");
  get("#milestones").onclick = event => {
    const button = event.target.closest("button[data-week]");
    if (!button) return;
    selectWeek(button.dataset.week);
    get(".milestone-jump").open = false;
    get("#week-title").focus();
    get("#week-title").scrollIntoView({block:"start"});
  };
  get(".phase-list").innerHTML = data.blocks.map((b,i) =>
    `<button type="button" data-phase="${i}">${b.name}<span>W${b.first}–${b.last}</span></button>`).join("");
  function selectWeek(value) { selected = Math.min(52, Math.max(1, Number(value))); draw(); }
  get("#week-slider").oninput = e => selectWeek(e.target.value);
  get("#choose-week").onchange = e => selectWeek(e.target.value);
  get("#earlier").onclick = () => selectWeek(selected - 1);
  get("#later").onclick = () => selectWeek(selected + 1);
  get("#checkin").onclick = () => selectWeek(checkin);
  root.querySelectorAll("[data-phase]").forEach(button => button.onclick = () => selectWeek(data.blocks[Number(button.dataset.phase)].first));
  root.querySelectorAll("[data-path]").forEach(button => button.onclick = () => {
    pathIndex = Number(button.dataset.path);
    if (pathIndex && !extra.weeks[selected-1].current.length) selected = extra.weeks.find(w => w.current.length).week;
    draw();
  });
  root.querySelectorAll("[data-role-choice]").forEach(button => button.onclick = () => {
    root.dataset.role = button.dataset.roleChoice;
    root.querySelectorAll("[data-role-choice]").forEach(b => b.setAttribute("aria-pressed", b === button));
    if (root.dataset.role === "athlete") pathIndex = 0;
    draw();
  });
  draw(false);
})();
