"""The kinds of work, and the fixed steps of each. Data only."""

TYPES = ["bug", "change", "question", "feature", "refactor", "docs", "project"]
MODES = ["only plan", "jump in"]

# Ends with `approve` instead of `tick`, which is where `only plan` stops the work.
PLAN_STEP = "Agree the plan"
LAST_STEP = "Finish"
# In a list of tasks the main agent does this one.
REVIEW_STEP = "Review"
# The playbook skill explains each step under a heading with the same name, in the file of
# its flow, such as bug.md. Rename a step in both places.
FIRST_STEPS = {
    "bug": ["Failing test", "Cause and fix", "Apply the fix", "Same mistake elsewhere", LAST_STEP],
    "feature": ["Explore", "Settle open questions", PLAN_STEP],
    "refactor": ["Find what depends on it", PLAN_STEP],
    "docs": ["Give each fact its place", PLAN_STEP],
    "project": ["Settle what it is", PLAN_STEP],
}
FIRST_STEPS["change"] = FIRST_STEPS["feature"]
# What `approve` adds before and after the slices of the plan.
BUILD_STEPS = {
    "refactor": (["Pin today's behaviour"], [REVIEW_STEP, LAST_STEP]),
    "project": (["Skeleton that runs", "Starting docs", "Record the features"], [LAST_STEP]),
}
# What `steps --flow` switches to.
FLOWS = {
    "diagnose": ["Diagnose", "Same mistake elsewhere", REVIEW_STEP, LAST_STEP],
    "replan": [PLAN_STEP],
}
