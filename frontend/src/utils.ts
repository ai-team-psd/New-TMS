import type { ApiError } from "./client"
import useCustomToast from "./hooks/useCustomToast"
import polyline from "@mapbox/polyline";

export const emailPattern = {
  value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
  message: "Invalid email address",
}

export const namePattern = {
  value: /^[A-Za-z\s\u00C0-\u017F]{1,30}$/,
  message: "Invalid name",
}

export const passwordRules = (isRequired = true) => {
  const rules: any = {
    minLength: {
      value: 8,
      message: "Password must be at least 8 characters",
    },
  }

  if (isRequired) {
    rules.required = "Password is required"
  }

  return rules
}

export const confirmPasswordRules = (
  getValues: () => any,
  isRequired = true,
) => {
  const rules: any = {
    validate: (value: string) => {
      const password = getValues().password || getValues().new_password
      return value === password ? true : "The passwords do not match"
    },
  }

  if (isRequired) {
    rules.required = "Password confirmation is required"
  }

  return rules
}

export const handleError = (err: ApiError) => {
  const { showErrorToast } = useCustomToast()
  const errDetail = (err.body as any)?.detail
  let errorMessage = errDetail || "Something went wrong."
  if (Array.isArray(errDetail) && errDetail.length > 0) {
    errorMessage = errDetail[0].msg
  }
  showErrorToast(errorMessage)
}

/**
 * Decodes a Google-encoded polyline into Leaflet-friendly [lat, lng] coordinates.
 * @param encoded - Encoded polyline string
 * @returns Array of [latitude, longitude] tuples
 */
export function decodePolyline(encoded: string): [number, number][] {
  return polyline.decode(encoded).map(([lat, lng]) => [lat, lng]);
}

/**
 * Determines the road color based on the difference between traffic duration and normal duration
 * @param duration_in_traffic - Duration in traffic (string or number)
 * @param duration - Normal duration (string or number)
 * @returns A color string based on traffic conditions
 */
export function getTrafficColor(duration_in_traffic: string | number, duration: string | number): string {
  // Extract numbers from strings if needed
  const extractNumber = (value: string | number): number => {
    if (typeof value === 'number') return value;
    // Extract the first number found in the string
    const matches = value.match(/\d+(\.\d+)?/);
    return matches ? parseFloat(matches[0]) : 0;
  };
  
  const trafficDuration = extractNumber(duration_in_traffic);
  const normalDuration = extractNumber(duration);
  
  // Calculate the difference
  const difference = trafficDuration - normalDuration;
  // Determine color based on difference
  if (difference < -1) {
    return "green"; // Traffic is faster than normal by more than 1 unit
  } else if (difference <= 1) {
    return "green"; // Traffic is normal or slightly slower (up to 1 unit)
  } else if (difference <= 2) {
    return "red"; // Traffic is slower by 1-2 units
  } else if (difference <= 3) {
    return "brown"; // Traffic is slower by 2-3 units
  } else {
    return "darkred"; // Traffic is much slower by more than 3 units
  }
}