package com.campus.device.common;

public class SerialNumberValidator {
    public static boolean isValidSn(String sn) {
        return sn != null && sn.matches("^CMP-[A-Z0-9]{8}$");
    }
}
