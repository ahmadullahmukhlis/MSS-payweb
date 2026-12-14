import json,pytest
from pyweb.docker_dev import COMPOSE
from pyweb.sail_workers import overlay,write
def test_worker_overlay_does_not_copy_ports(tmp_path):
    (tmp_path/COMPOSE).write_text(json.dumps({"services":{"app":{"build":{"context":"./pyweb-docker"},"ports":["127.0.0.1:8000:8000"],"environment":{"APP_ENV":"local"}}}}))
    services=overlay(tmp_path,workers=2,scheduler=True)["services"]
    assert set(services)=={"worker-1","worker-2","scheduler"}
    assert all("ports" not in s and "healthcheck" not in s for s in services.values())
    assert services["worker-1"]["command"]==["pyweb","queue:work"]
    assert write(tmp_path).is_file()
    with pytest.raises(FileExistsError):write(tmp_path)
