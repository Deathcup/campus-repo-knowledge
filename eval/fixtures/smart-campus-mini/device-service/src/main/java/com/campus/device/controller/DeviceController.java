package com.campus.device.controller;

@RequestMapping("/api/v1/devices")
public class DeviceController {
    private final DeviceService deviceService;

    @GetMapping("/health")
    public String health() {
        return "UP";
    }

    @PostMapping("/register")
    public DeviceResp register(RegisterDeviceReq req) {
        return deviceService.registerDevice(req);
    }

    @DeleteMapping("/{deviceId}")
    public void decommission(String deviceId) {
        deviceService.decommissionDevice(deviceId);
    }
}
