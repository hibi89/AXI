# Backend40 · public functional contract v1

Freeze the request list, family split and independent expected JSON outputs before implementing candidates. Each task accepts a JSON object and returns one JSON value. All probes must match exactly, including type. Exceptions and timeouts fail the task. No partial credit. The median over successful runs alone is not a quality score.

20 development, 10 validation, 10 public regression tasks. None qualify as a secret holdout. Future private inputs must replace the final split for unseen claims. The solver receives only the requirement and parameter names. The evaluation harness owns the probe values and labels. Generated programs are bounded data expressions. They have no file, network or executable capabilities. Fixed reference expressions test the execution path only. Do not train on validation or regression outputs. Model quality, general coding ability and the 100-point domain rubric are separate.
