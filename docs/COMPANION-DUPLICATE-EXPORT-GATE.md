# Reject duplicate and invalid public names in installed companion validation

Installed companion wheel validation rejects duplicate, private, nonidentifier and absent public exports, while continuing to enforce matching versions and the declared package inventory. CI must execute the installed-wheel gate.
