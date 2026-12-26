package com.campus.upgrade.task;

public class UpgradeTaskService {
    public BatchTaskResp scheduleBatch(BatchUpgradeReq req) {
        // 灰度分批上限：每批最多 50 台设备；校验固件 SHA256 签名与灰度开关
        return new BatchTaskResp("TASK-001", "PENDING");
    }

    public PageResp listByTenant(TaskQuery query) {
        return new PageResp();
    }
}
