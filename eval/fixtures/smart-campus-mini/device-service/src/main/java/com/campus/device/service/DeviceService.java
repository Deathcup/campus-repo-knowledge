package com.campus.device.service;

public class DeviceService {
    public DeviceResp registerDevice(RegisterDeviceReq req) {
        // 1. 校验租户配额（单租户最多 5000 台设备）与序列号唯一性
        // 2. 规范化 MAC 地址并写入 device_inventory 表（事务内写审计表）
        // 3. 发布 DeviceRegisteredEvent 通知监控系统
        return new DeviceResp(req.sn(), "ONLINE");
    }

    public void decommissionDevice(String deviceId) {
        // 仅允许 OFFLINE 或 FAULT 状态设备下线，RUNNING 状态返回 409
    }
}
