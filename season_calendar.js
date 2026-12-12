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
  const firstChange = extra.weeks.find(v => v.current.length)?.week;
  let selected = checkin;
  let pathIndex = 0;

  function raceEvidence() {
    const card = document.querySelector("#forecast-card");
    const get = selector => card.querySelector(selector);
    const set = (selector,value) => { get(selector).textContent = value; };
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
      set("#forecast-next", "No finish or split forecast yet — " + report.next_step[0].toLowerCase()+report.next_step.slice(1));
      const table = get("#forecast-output tbody");
      table.replaceChildren();
      for (const scenario of report.scenarios) {
        const row = table.insertRow();
        const heading = document.createElement("th");
        heading.scope = "row";
        heading.textContent = scenario.name;
        row.append(heading);
        row.insertCell().textContent = scenario.provenance;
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
        ? ["Check Saturday with your coach", "You have two hours free. Your three-hour ride is still on the calendar. Check with your coach before you ride."]
        : ["Review Saturday’s ride", "Maya’s shift leaves 2 h for a 3 h ride. Discuss shortening it to 2 h. The calendar stays unchanged until coach approval."];
    }
    if (!athlete) return [w.choice, w.reason];
    if (w.choice === "Coach review") return ["Confirm Wednesday with your coach", "Your 30-minute window is recorded. The current ride is pending review."];
    if (w.missing) return ["Check your log", "Tell your coach whether the missing session happened."];
    if (w.choice === "Retest") return ["Repeat the check with your coach", "Keep the bike setup and run loop the same so the two runs can be compared."];
    if (w.kind === "Race") return ["Race week", "Check the race plan with your coach. Sunday is reserved for the event."];
    return [w.choice === "Keep" ? "Week reviewed" : "Preview with your coach", w.choice === "Keep" ? "All planned sessions have a log." : "Confirm the sessions before you change anything."];
  }

  function drawTimeline(path, w, b, athlete) {
    // The selected calendar stays intact. Only the explicit comparison shows extra time.
    const scenario = pathIndex === 1;
    const minutes = v => v.current.length ? v.total : v.selected;
    const group = path.weeks.slice(b.first - 1, b.last);
    const volumes = group.map(minutes);
    const label = w.current.length ? "if confirmed" : "planned";
    set("#volume-label", scenario ? "Scenario hours" : "Plan hours");
    const total = volumes.reduce((s, x) => s + x, 0);
    set("#phase-summary", `${b.name} · ${hours(total / group.length)} average · ${hours(Math.max(...volumes))} largest week`);
    set("#phase-dates", `${date(group[0].start)} – ${date(group.at(-1).end)} · ${group.length} weeks`);
    const note = scenario
      ? `An extra hour on ${extra.conditional} Saturdays would allow a longer ride. Time is unconfirmed. ${w.current.length ? "This week would change." : "This week is the same on both paths."}`
      : "These are the selected calendar hours. Proposed edits and race-day time are excluded.";
    set("#path-note", athlete ? "Your calendar is unchanged. Review any conflicts with your coach." : note);
    get("#first-change").hidden = !scenario || !firstChange;
    set("#week-peak", `W${w.week} · ${hours(minutes(w))} ${label}`);
    root.querySelectorAll("[data-path]").forEach(el => el.setAttribute("aria-pressed", Number(el.dataset.path) === pathIndex));
    root.querySelectorAll("[data-phase]").forEach(el => el.setAttribute("aria-pressed", Number(el.dataset.phase) === w.block));
    const recorded = v => v.week <= selected && v.completed != null ? v.completed : 0;
    const ceiling = Math.max(extra.peak, ...path.weeks.map(recorded));
    get(".week-bars").innerHTML = path.weeks.map(v =>
      `<i class="${v.week === selected ? "selected" : ""}" style="height:${100*minutes(v)/ceiling}%">
       <em style="height:${100*recorded(v)/minutes(v)}%"></em></i>`).join("");
    get("#week-slider").value = selected;
    get("#week-slider").setAttribute("aria-valuetext", `Week ${selected}, ${date(w.start,true)}, ${b.name}, ${hours(minutes(w))} ${label}`);
    const start = Math.max(0,Math.min(selected-2,path.weeks.length-3));
    get("#season-rows").innerHTML = path.weeks.slice(start,start+3).map(v => {
      const phase = data.blocks[v.block].name;
      const kind = v.kind === phase ? phase : phase+" · "+v.kind;
      return `<button type="button" data-row="${v.week}" aria-current="${v.week === selected}">
        <span><b>W${v.week} · ${date(v.start)}</b><small>${kind}</small></span>
        <span><b>${hours(minutes(v))}</b><small>${v.current.length ? "If confirmed" : "Planned"}</small></span>
        <span><b>${v.focus}</b><small>${v.fallback}</small></span>
      </button>`;
    }).join("");
    const milestones = base.weeks.filter(v => v.due || (v.cap.note && v.cap.source <= w.as_of) || ["Recovery","Race"].includes(v.kind));
    get("#milestones").innerHTML = milestones.map(v => {
      const name = v.cap.reported ? "Work shift" : v.due ? "Retest" : v.kind;
      const when = v.due || (v.kind === "Race" ? data.race : v.start);
      return `<button type="button" data-week="${v.week}">W${v.week} · ${name}<span>${date(when,true)}</span></button>`;
    }).join("");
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
    if (!athlete && w.selected !== w.total) items.push([w.current.length ? "If confirmed" : "Proposed", hours(w.total)]);
    get(".weekly-data").innerHTML = items.map(([label, text]) => `<div>${label}<b>${text}</b></div>`).join("");
    const planned = athlete ? w.sessions.map(s => ({...s, minutes:s.planned})) : w.sessions;
    const sportTotals = Object.keys(sports).map(key => {
      const total = planned.filter(s => s.sport === key).reduce((sum,s) => sum + s.minutes,0);
      return `<span>${sports[key]} <b>${hours(total)}</b></span>`;
    });
    get("#allocation").innerHTML = `<b>${athlete || w.selected === w.total ? "Plan" : "Proposed"}</b>${sportTotals.join("")}<span>Hard days <b>${w.hard} of ${w.cap.hard}</b></span>`;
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
    set("#next", athlete ? next.replace("Next matched check", "Next check") : next);
    if (athlete) {
      set("#latest-gap", b.athlete);
      set("#gap-note", w.cap.reported ? "The shift changes your available time. Your coach will review the ride with you." : "");
    } else {
      set("#latest-gap", test ? `${date(test.date,true)} · The last 10 minutes were ${test.change} s/km slower than the first.` : "No matched test available.");
      const gap = test && test.change > data.goal ? (test.change-data.goal)+" s/km above the target. " : "";
      set("#gap-note", gap + b.alternative);
    }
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
    const history = data.tests.filter(t => t.known_on <= w.as_of).map(t =>
      `<li>${date(t.date,true)} · ${t.source_type} · ${t.reason ? "Excluded. " + t.reason : t.change + " s/km slowdown"}</li>`).join("");
    const audit = w.as_of === data.asOf ? `<p>${a.imported} activity rows, ${a.duplicates} duplicate copy, ${a.recordings} distinct recordings, ${a.missing} missing log (W22), ${a.excluded} incompatible test (W23).</p>` : "";
    get("#source-data").innerHTML = `<p><b>Known by ${date(w.as_of,true)}</b> · Analyzer JSON · Timed first and last 10 minutes.</p>
      <ul>${history}</ul>${audit}
      <p>Garmin seconds and TrainingPeaks minutes are matched by recording ID. Missing logs leave completion unknown.</p>`;
  }

  function strip(w, athlete) {
    const past = w.week < checkin;
    const [title,reason] = decision(w,athlete);
    const available = base.weeks[w.week-1].cap.total;
    const changed = w.selected !== w.total;
    const pending = ["Adapt","Check records","Coach review"].includes(w.choice);
    get(".decision-strip").classList.toggle("pending",pending);
    set("#season-date", "Fictional athlete · " + (past ? "History through " : "") + date(w.as_of,true));
    set("#strip-title", `${w.week===checkin ? "This week" : past ? "Past week" : "Upcoming week"} · W${w.week} · ${date(w.start)} – ${date(w.end,true)}`);
    set("#choice",title);
    const stats = [["Planned",w.selected],["Available",available]];
    if (!athlete && changed) stats.push([w.current.length ? "If confirmed" : "Proposed",w.total]);
    get("#week-preview").innerHTML = stats.map(([name,n])=>`<span>${name}<b>${hours(n)}</b></span>`).join("");
    set("#why",reason);
    set("#calendar-decision",title+" · "+reason);
    const showFriday = !past && data.friday && data.friday.context.date <= w.as_of;
    get("#friday-review").hidden = !showFriday;
    get("#friday-link").hidden = !showFriday;
    get("#coverage-snapshot").hidden = past;
    set("#snapshot-cutoff",past ? "Historical view through "+date(w.as_of,true)+". Open the evidence beside this week’s decision for the tests available then." : "");
    set(".footnote",past ? "Historical view · "+date(w.as_of,true) : "Last checked "+date(data.asOf,true)+" · No newer data");
    return `${hours(w.selected)} planned. ${hours(available)} available. ${changed && !athlete ? hours(w.total)+" proposed. " : ""}${title}. ${reason}`;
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
    const announcement = strip(w,athlete);
    calendar(w,athlete);
    evidence(w,b,athlete);
    if (announce) set("[role=status]", `${root.dataset.role} view. ${pathIndex ? "Longer Saturday scenario." : "Current schedule."} Week ${w.week}, ${date(w.start,true)}. ${announcement} ${get("#next").textContent}`);
  }

  for (const [i,path] of data.paths.entries()) {
    const sum = path.weeks.reduce((s,v)=>s+(v.current.length ? v.total : v.selected),0);
    set(i ? "#path-extra" : "#path-base", `${hours(path.peak)} peak · ${hours(sum / 52)} average${i ? " · " + extra.conditional + " longer rides" : ""}`);
  }
  set("#first-change","Jump to first changed week · W"+firstChange);
  get("#choose-week").innerHTML = base.weeks.map(w => `<option value="${w.week}">W${w.week} · ${date(w.start)}</option>`).join("");
  get("#season-rows").onclick = e => {
    const item=e.target.closest("[data-row]");
    if (item) { selectWeek(item.dataset.row); get("#week-title").focus(); }
  };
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
  get("#checkin").onclick = () => {
    pathIndex = 0;
    selectWeek(checkin);
    get("#choice").focus();
  };
  get("#first-change").onclick = () => {
    if (pathIndex && firstChange) { selectWeek(firstChange); get("#week-title").focus(); }
  };
  root.querySelectorAll("[data-phase]").forEach(button => button.onclick = () => selectWeek(data.blocks[Number(button.dataset.phase)].first));
  root.querySelectorAll("[data-path]").forEach(button => button.onclick = () => {
    pathIndex = Number(button.dataset.path);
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
