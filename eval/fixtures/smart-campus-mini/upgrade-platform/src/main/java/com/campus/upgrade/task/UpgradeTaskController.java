package com.campus.upgrade.task;

@RequestMapping("/api/v1/upgrades")
public class UpgradeTaskController {
    @PostMapping("/batch")
    public BatchTaskResp createBatchUpgrade(BatchUpgradeReq req) {
        return taskService.scheduleBatch(req);
    }

    @GetMapping("/tasks")
    public PageResp listTasks(TaskQuery query) {
        return taskService.listByTenant(query);
    }
}
