import os

from RAG.config import CONFIG
from RAG.policyChunker import PyDocxChunker

# no model and no ollama here, these run with the normal pytest run


def testManifestSkipsSupersededPolicy():
    rows = PyDocxChunker(CONFIG).read_manifest()
    sourceIds = [row["source_id"] for row in rows]

    assert "KB-001-OLD" not in sourceIds
    assert "KB-001" in sourceIds
    assert len(sourceIds) == 12


def testEveryApprovedPolicyHasText():
    chunker = PyDocxChunker(CONFIG)
    for row in chunker.read_manifest():
        path = os.path.join(CONFIG.policies_dir, row["relative_path"])
        text = chunker.read_document(path)
        assert text.strip(), f"{row['source_id']} has no text"


def testTableTextIsIncluded():
    # in KB-001 the Definitions section is only a table
    chunker = PyDocxChunker(CONFIG)
    path = os.path.join(CONFIG.policies_dir, "01_Current_Approved_Policies",
                        "KB-001_Enterprise_Complaint_Management_Policy.docx")
    text = chunker.read_document(path)

    assert "Term | Operational definition | Boundary / note" in text


def testParagraphsAndTablesStayInOrder():
    chunker = PyDocxChunker(CONFIG)
    path = os.path.join(CONFIG.policies_dir, "01_Current_Approved_Policies",
                        "KB-001_Enterprise_Complaint_Management_Policy.docx")
    text = chunker.read_document(path)

    definitionsHeading = text.index("2. Definitions")
    definitionsTable = text.index("Term | Operational definition")
    rolesHeading = text.index("3. Roles and Responsibilities")
    assert definitionsHeading < definitionsTable < rolesHeading
