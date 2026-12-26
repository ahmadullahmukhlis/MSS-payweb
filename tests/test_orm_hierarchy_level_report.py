from pyweb.orm_hierarchy_traversal import Hierarchy,HierarchyNode

def test_hierarchy_reports(monkeypatch):
    hierarchy=object.__new__(Hierarchy)
    rows=(HierarchyNode(2,1,1),HierarchyNode(3,1,1),HierarchyNode(4,2,2))
    monkeypatch.setattr(hierarchy,"descendants",lambda identity,include_root=False:rows)
    assert hierarchy.descendant_levels(1)=={1:rows[:2],2:rows[2:]}
    assert hierarchy.descendant_report(1)=={"count":3,"maximum_depth":2,"level_counts":{1:2,2:1}}
