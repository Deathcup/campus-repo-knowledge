package com.campus.upgrade.audit;

@RequestMapping("/api/v1/upgrade-audit")
public class UpgradeAuditController {
    @PostMapping("/export")
    public ExportResp exportAudit(AuditExportReq req) {
        return auditService.exportCsv(req);
    }
}
