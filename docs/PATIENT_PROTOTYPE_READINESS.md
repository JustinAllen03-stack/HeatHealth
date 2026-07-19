# Patient prototype readiness

## Current status: research prototype only

HeatCycle combines real weather with **synthetic** cycle and wearable physiology.
It can validate software behavior and user experience, but cannot support an
individual health claim, a clinical recommendation, risk triage, or patient care.

The patient-facing page intentionally displays only:

- heat context relative to a city baseline;
- observed wearable values versus a prior personal model estimate; and
- explicit data provenance and safety guardrails.

## What is required before a real patient deployment

1. Consented, longitudinal wearable and cycle data with documented data quality.
2. An independently held-out clinical validation study that includes the intended
   population, geographies, devices, and heat conditions.
3. Predefined safety endpoints, error analysis, fairness monitoring, calibrated
   uncertainty, and a process for post-deployment monitoring.
4. Privacy/security design: informed consent, data minimization, access control,
   retention rules, incident response, and applicable legal review.
5. Regulatory and clinical review of every intended claim and workflow. Patient-
   specific predictive software can trigger medical-device considerations; the
   product must be assessed against the relevant jurisdiction's requirements.

## Prototype boundary

The safe next milestone is usability testing with synthetic/demo data. Do not
connect it to real patients or make a clinical claim until the requirements above
are met.
