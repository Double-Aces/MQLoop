# MQL5 Coding Rules

## MQLoop MCP path specification

- **Always use absolute paths for compile / save filepath**

## Pointer operator

- The `->` operator is not available in MQL5
- Use the dot `.` operator for all member access

## On syntax errors

- When an error occurs, verify that the command actually exists in MQL5
- Do not assume C++ commands are available in MQL5

## Code structure

### Configurable variable placement
- **Place configurable variables at the top of the code**
- Ensure visibility and ease of modification
- Include not only `input` variables, but also **hardcoded constants and thresholds that may need tuning**

Target variables:
- `input` variables (user-configurable from the settings panel)
- Constants (with `const` qualifier)
- Thresholds and coefficients that may need tuning
- Magic numbers (values that may need adjustment later)

Example:
```mql5
// ========== Configurable variables (top of code) ==========

// User input parameters
input int MaPeriod = 14;
input double LotSize = 0.1;
input int StopLoss = 100;

// Internal tuning parameters
const double RISK_RATIO = 2.0;           // Risk-reward ratio
const int MIN_SIGNAL_STRENGTH = 5;       // Minimum signal strength
const double SPREAD_THRESHOLD = 0.0003;  // Spread threshold

// Magic number (identification)
const int MAGIC_NUMBER = 12345;

// ========== Code below ==========
```

Bad example:
```mql5
// Thresholds scattered throughout the code
void CheckSignal() {
   if(signal > 5) {  // What is this 5? Hard to find when you want to change it
      // ...
   }
}
```
