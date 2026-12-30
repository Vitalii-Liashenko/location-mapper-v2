import os

# Tests must not send traces, even when the shell has tracing switched on.
# Set at import time: LangSmith caches the environment variables it has read.
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
