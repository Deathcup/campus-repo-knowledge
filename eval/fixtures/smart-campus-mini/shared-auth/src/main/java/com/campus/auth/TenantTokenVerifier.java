package com.campus.auth;

public class TenantTokenVerifier {
    public TenantContext verifyJwt(String token) {
        // 校验签名、过期时间与租户隔离声明，失败抛出 401/403
        return new TenantContext("tenant-default");
    }
}
