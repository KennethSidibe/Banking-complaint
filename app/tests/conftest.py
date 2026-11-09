import os

# REVERSE_ORDER=1 pytest ... runs every test in the opposite order
# used to prove the tests don't depend on each other (3.4.2 step 4)
def pytest_collection_modifyitems(config, items):
    if os.getenv("REVERSE_ORDER") == "1":
        items.reverse()
