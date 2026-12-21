# AI-assisted development disclosure

AnalogScope was built in a single session by the project owner working with Claude (Anthropic) acting as an AI coding agent.

## What the AI did
* Chose the circuit topology and sizing, the measurement methods, the specification table, the fault scenarios and the diagnosis rules.
* Wrote all source code, tests, MATLAB/Octave scripts, netlists, diagrams, dashboard, CI configuration and documentation.
* Ran the simulations, tests, mutation checks and the Octave cross-check, and reported the raw results (logs are committed under `docs/` and `matlab/`).
* Found and fixed bugs in its own first drafts, all from simulation or test evidence:
  op-amp inputs wired with the wrong polarity (output stuck at 0 V); an NMOS-input buffer that limited the output swing to ≥ 0.6 V (fixed with a PMOS-input version); a flicker-noise coefficient ~30× too strong; a wrong column index when parsing ngspice output; `sine_analysis` returning NaN for a noise-free sine; a ramp that was too short when the ADC had a 4 LSB offset; and a first set of tests in which three ADC mutants were caught only by the regression file (two analytic tests were added).
* Created, pushed and deployed the repository and the Streamlit app using the owner's accounts at the owner's request (same workflow as PowerLens and ModemLab).

## What the human did
* Defined the project goals, scope and constraints: simulation-based validation only, free tools only, honest claims, project-defined specs, learning exercises kept separate and not marked as done.
* Owns and is responsible for the published repository. **Before using it in an application or interview the owner should read the code, run the commands in the README and be able to explain every number.** `docs/LEARNING_EXERCISES.md` exists for that.

## Learning exercises
Listed in `docs/LEARNING_EXERCISES.md`. **None are marked completed.** Update this file yourself when you do one.

## Verification policy
Only numbers produced by `make test`, `make mutation`, `make report` and `make octave` are quoted in the README, documentation, interview notes and CV text. Nothing here claims measured silicon, laboratory hardware results, SolarEdge requirements or production quality.
Simulated numbers depend on generic level-1 transistor models and on assumptions listed in the README ("Limitations").

## Reproducing the verification
See "Verify everything" in README.md.
