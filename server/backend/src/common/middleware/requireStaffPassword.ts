import { createHash, timingSafeEqual } from "node:crypto";
import type { RequestHandler } from "express";
import { StatusCodes } from "http-status-codes";
import { ServiceResponse } from "@/common/models/serviceResponse";
import { env } from "@/common/utils/envConfig";
import { handleServiceResponse } from "@/common/utils/httpHandlers";

export const STAFF_PASSWORD_HEADER = "x-staff-password";

// Hashing first gives equal-length buffers, so the comparison takes the same time for any guess
function matches(given: string, expected: string): boolean {
	const digest = (value: string) => createHash("sha256").update(value).digest();
	return timingSafeEqual(digest(given), digest(expected));
}

// Guards the staff endpoints with STAFF_PASSWORD (no check when STAFF_PASSWORD is empty)
export const requireStaffPassword: RequestHandler = (req, res, next) => {
	if (!env.STAFF_PASSWORD || matches(req.get(STAFF_PASSWORD_HEADER) ?? "", env.STAFF_PASSWORD)) {
		return next();
	}

	const serviceResponse = ServiceResponse.failure("Invalid or missing staff password", null, StatusCodes.UNAUTHORIZED);
	return handleServiceResponse(serviceResponse, res);
};
