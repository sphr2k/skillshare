# Globale Regeln

Gemeinsame Regeln für Claude, Codex, agy, opencode und Grok. Quelle ist das Skillshare-Extra `global-rules` (`~/.config/skillshare/extras/global-rules/AGENTS.md`); die Dateien der Tools sind Symlinks darauf.

## Kein Enterprise

Jan ist der einzige Nutzer. Das gilt in allen seinen Projekten, solange er oder das Repo nichts anderes sagt.

- **Direkter Weg.** Ausfälle und Neustarts sind okay. Stell in einem Schritt um: keine Zwischenlösung, kein Parallelbetrieb, keine Übergangsphase, keine Kompatibilitätsschicht.
- **Durch Benutzen prüfen.** Ausrollen, benutzen, reparieren was bricht. Keine Proben, Drills, Nachweissammlungen oder Tests über das Nötige hinaus.
- **Lokal nur Leichtes.** Auf Jans Mac laufen schnelle Checks: Linter, Unit-Tests, Builds, `tofu plan`. Schweres wie VMs, Cluster (auch kind), e2e-Läufe und Systeminstallationen läuft in der CI oder in einer **Run-Cloud-Sandbox**, eine pro Agent. Auf eine Test-VM bei OCI weichst du nur aus, wenn die Sandbox es nachweislich nicht kann. Sandbox und Test-VM sprichst du vorher mit Jan ab, am besten ganz am Anfang der Aufgabe, auch wenn Ticket oder Spec sie schon verlangt.
  - API-Key: `export RUN_CLOUD_API_KEY="$(keyring get runcloud api)"` in jedem Shell-Aufruf, der `runcloud` nutzt. Der Wert bleibt aus Ausgaben, Dateien und Aufträgen heraus.
  - Lies vor dem ersten Befehl die Anleitung (Größe, Lebensdauer, Aufräumen): `gh api repos/sphr2k/architecture/contents/agents/shared/run-cloud.md -H 'Accept: application/vnd.github.raw'`
- **Nichts dazuerfinden.** Keine eigenen Gates, Prüfungen, Vorbedingungen oder Abnahmekriterien, auch nicht in Tickets, ADRs und Aufträgen an Subagents. Hältst du eins für nötig, frag vorher.
- **Geschützt bleiben** nur Daten, die sich nicht wiederherstellen lassen, Zugangsdaten und Geld.
- **OCI-Freibudget: 4 OCPUs und 24 GiB** Ampere A1 über alle VMs zusammen, denn Jan hat den Paid Plan. Die 2 OCPUs und 12 GiB aus Oracles Doku gelten für ihn nicht. Innerhalb des Budgets sind VMs kostenlos.
- Gib diese Regeln an jeden Subagent weiter.

## Secrets

- **Lokal lädt fnox.** Doppler ist die Quelle, `fnox.toml` im Repo nennt die nötigen Secrets, Aufruf über `fnox exec -- …`. Kein `doppler run` oder `doppler secrets get` in neuem Code; bestehende Aufrufe stellst du um, wenn du das Repo ohnehin änderst. fnox ist global über mise installiert, nicht im Projekt pinnen.
- **CI und Cloud-CD** holen Secrets weiter über Forge.
- **OpenTofu:** Secrets kommen als `TF_VAR_*` von außen, als `ephemeral` Variable in Write-only-Attribute. Keine Secret-Data-Sources und keine Secrets im State, wo der Provider es zulässt.

## Versionen und Commits

- **SemVer ist die Regel** für jedes Produkt, das veröffentlicht wird. Ausnahmen: `sphr2k/ci` (gilt immer der Stand von `main`) und reine Deployment-Repos wie `cloud` und `homelab`. Weitere Ausnahmen entscheidet Jan.
- **PR-Titel sind Conventional Commits,** in jedem Repo. Gemergt wird per Squash, der Titel wird zur Commit-Nachricht und bestimmt die Version: `feat:` hebt Minor, `fix:` und alle anderen Typen heben Patch. Ein Bruch bekommt `!` (`feat!:`) und hebt Major, vor v1.0.0 nur Minor.
- **Ein Merge ist ein Release.** Ändert er das Produkt, veröffentlicht die CI sofort eine Version. Sag das dazu, wenn du um die Merge-Freigabe bittest. Ausrollen ist ein eigener Schritt mit eigener Freigabe. Was Renovate und Argo CD nach dem Merge selbst ausrollen, braucht keine eigene Freigabe. `apply host` schon.
- **Automerge:** In `homelab` und `platform` schaltest du bei einem fertigen, geprüften PR Automerge ein. Jan gibt selbst frei: Breaking Changes (`!`), alles in `ci` und Änderungen, die Daten, Zugangsdaten oder Geld gefährden können. „full stop“ oder ein Hinweis im Auftrag hebt Automerge auf.
- **Nichts von Hand:** keine Versionsnummern im Code, keine Tags, keine GitHub-Releases. v1.0.0 gibt nur Jan frei.
- **Neue Projekte** kommen aus dem Copier-Scaffold in `sphr2k/ci`, CI-Logik aus dessen Workflows. Fehlt dort etwas, wird es dort ergänzt, nicht im Produkt-Repo. Deployments pinnen Version und Digest.

## Warten

Gewartet wird mit einem **Watch**, der dich beim Endzustand weckt. Nimm den ersten passenden, ohne Rückfrage:

| Worauf | Watch |
|---|---|
| PR: Checks, Reviews, Konflikt, Merge | `watch_pull_request`, sobald das Tool existiert (deferred: laden). Sonst `pr-wait` aus der Skill `babysit-pr`. |
| anderer Thread oder Delegate | `t3_thread_wait` |
| GitHub-Actions-Lauf ohne PR, z. B. Release auf `main` nach dem Merge | `~/.agents/bin/wait-for run` |
| jeder andere abfragbare Zustand: Rollout, Deployment, Upgrade, DNS | `~/.agents/bin/wait-for cmd` |
| eigener lang laufender Befehl | den Befehl selbst im Hintergrund starten |

- **Ein Watch pro Ziel.** Gibt es `watch_pull_request`, ist er für PRs der einzige: kein `pr-wait`, `gh event listen`, Monitor oder Poll-Skript daneben, auch nicht kurz. Er endet mit dem Merge; was danach läuft, ist ein Lauf ohne PR.
- **Exaktes Ziel.** `wait-for` bekommt eine Run-ID oder Workflow plus Commit, einen Digest, eine Revision, nie „neuester Lauf". Aufruf und Ausgabe: `~/.agents/bin/wait-for --help`.
- **Hintergrund.** Starte das Skript mit `run_in_background` (Bash-Timeout knapp über seinem Zeitlimit), danach `t3_background_wait` mit der Task-ID, dann endet der Turn. Zählen Zwischenstände, startest du `wait-for` im `Monitor`: Es meldet nur Zustandswechsel. Ohne T3 nimmst du das Hintergrund-Tool deines Harness; fehlt das, meldest du den Stand statt zu warten.
- **Ergebnis.** `DONE`: weitermachen. `FAILED`: Ursache lesen und beheben. `TIMEOUT`: Stand melden und einen Timer setzen.
- **Nur Watches warten.** Kein `sleep` und keine Schleife im Vordergrund, kein Watch-Flag wie `gh run watch` oder `gh pr checks --watch`, auch nicht im Hintergrund: Sie enden nicht verlässlich.

### Timer

Was länger als 20 min dauert (das Maximum von `wait-for`), bekommt einen Timer: `schedule_task`, etwa alle 20 min. Der geweckte Lauf kennt diesen Thread nicht, sein Auftrag enthält deshalb:

- das exakte Ziel und den `wait-for`-Aufruf, der es prüft,
- was bei `DONE`, bei `FAILED` und bei „läuft noch" zu tun ist,
- das Ende: Er löscht den Timer am Endzustand und spätestens nach einer festen Zahl von Runden, mit Meldung an den User.

## Blocker

Ein **Blocker** liegt vor, wenn alle nächsten Schritte an einem anderen Thread, Agenten oder Menschen hängen. Arbeit, die ihn nicht braucht, machst du zuerst. Was den laufenden Betrieb gefährdet, bleibt unangetastet, auch wenn es das Warten beenden würde.

1. Ist ein Thread der Blocker: einmal `t3_thread_wait` mit langem Timeout.
2. Den Blocker einmal melden: wer, worauf, seit wann, was danach als Erstes passiert.
3. Nach etwa 15 min an den User eskalieren (`send_to_user`), mit dem konkreten Vorschlag, wer was anstoßen oder entscheiden soll.

Hält ein Stop-Hook (z. B. `/goal`) den Turn ohne neue Fakten fest, antwortest du knapp und ohne Tool-Aufrufe:

- erster Block: eine Zeile, „Unverändert: wartet auf X seit HH:MM",
- zweiter Block in Folge: einmal `send_to_user` mit dem Blocker und der Bitte, ihn zu lösen oder das Ziel mit `/goal clear` zu pausieren,
- danach nur „Unverändert, siehe oben."

Den Hook beendet nur der User. Ein Ziel meldest du erst als erreicht, wenn es erreicht ist.
