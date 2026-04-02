import json

# ── Load tree ──────────────────────────────────────────────────────────────────

with open("data/contingency_policy_tree.json") as f:
    TREE = json.load(f)

# ── Build flat index for O(1) lookup by node id ────────────────────────────────

def build_index(node, index={}):
    index[node["id"]] = node
    for child in node.get("children", []):
        build_index(child, index)
    return index

INDEX = build_index(TREE)

# ── Core matching logic ────────────────────────────────────────────────────────

def matches(node, query: str) -> bool:
    """Check if a query is relevant to this node using keyword matching."""
    query_words = set(query.lower().split())
    searchable = (node["title"] + " " + node.get("summary", "")).lower()
    return any(word in searchable for word in query_words)

# ── Retrieval: traverse tree top-down ─────────────────────────────────────────

def retrieve(query: str, node=None, depth=0) -> list[dict]:
    """
    Traverse the tree top-down.
    - At each level, find nodes whose summary/title matches the query.
    - Recurse into matching nodes to find the most specific (deepest) match.
    - Return leaf-level content when found, or the best matching node otherwise.
    """
    if node is None:
        node = TREE

    results = []

    for child in node.get("children", []):
        if matches(child, query):
            # If this child has no children, it's a leaf — return its content
            if not child.get("children"):
                results.append({
                    "id": child["id"],
                    "title": child["title"],
                    "level": child["level"],
                    "content": child.get("content", child.get("summary", "")),
                    "path": get_path(child["id"])
                })
            else:
                # Recurse deeper to find more specific matches
                deeper = retrieve(query, child, depth + 1)
                if deeper:
                    results.extend(deeper)
                else:
                    # No deeper match — return this node's summary as context
                    results.append({
                        "id": child["id"],
                        "title": child["title"],
                        "level": child["level"],
                        "content": child.get("summary", ""),
                        "path": get_path(child["id"])
                    })

    return results

# ── Path tracer: show breadcrumb trail for auditability ───────────────────────

def get_path(node_id: str) -> str:
    """Return a breadcrumb path e.g. 'Root > Section 7 > 7b. System Backups'"""
    node = INDEX.get(node_id)
    if not node:
        return node_id

    path_parts = [node["title"]]
    parent_id = node.get("parent_id")

    while parent_id:
        parent = INDEX.get(parent_id)
        if parent:
            path_parts.insert(0, parent["title"])
            parent_id = parent.get("parent_id")
        else:
            break

    return " > ".join(path_parts)

# ── Format output for LLM prompt ──────────────────────────────────────────────

def build_context(query: str) -> str:
    """
    Main entry point.
    Returns a formatted context string ready to be injected into an LLM prompt.
    """
    results = retrieve(query)

    if not results:
        return "No relevant policy sections found for this query."

    lines = [f"Query: {query}\n", "Relevant policy excerpts:\n"]
    for r in results:
        lines.append(f"[{r['path']}]")
        lines.append(r["content"])
        lines.append("")

    return "\n".join(lines)

# ── Demo ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    test_queries = [
        "What are the backup requirements?",
        "Who is responsible for contingency training?",
        "What happens during system recovery?",
        "alternate processing site security",
        "What are the roles and responsibilities in the contingency plan?",
    ]

    for q in test_queries:
        print("=" * 60)
        print(build_context(q))