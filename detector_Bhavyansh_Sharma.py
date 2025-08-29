import sys
import re
import json
import pandas as pd

# Simple PII Redaction Utility
# ----------------------------
# Individual redact functions (feel free to change the logic to suit regional norms!)

def hide_phone(number):
    return re.sub(r"(\d{2})\d{6}(\d{2})", r"\1XXXXXX\2", number)

def hide_aadhar(aadhar):
    return re.sub(r"(\d{4})\s?(\d{4})\s?(\d{4})", r"XXXX XXXX \3", aadhar)

def hide_passport(passport):
    return re.sub(r"([A-Z])\d{6,7}", r"\1XXXXXXX", passport)

def hide_upi(upi):
    return re.sub(r"(^[^@]{2})[^@]+(@.*$)", r"\1XXX\2", upi)

def hide_email(email):
    return re.sub(r"(^.{2})[^@]*(@.*$)", r"\1XXX\2", email)

def hide_name(name):
    # Only mask full names (first last)
    bits = name.split()
    masked = [p[0] + "XXX" for p in bits]
    return " ".join(masked)

def hide_address(addr):
    return "[REDACTED_ADDRESS]"

def hide_ip(ip):
    return re.sub(r"\d+\.\d+\.\d+\.\d+", "[REDACTED_IP]", ip)

def hide_device(dev):
    return "[REDACTED_DEVICE]"

# Patterns to match obvious formats
phone_re = re.compile(r"^\d{10}$")
aadhar_re = re.compile(r"^\d{4}\s?\d{4}\s?\d{4}$")
passport_re = re.compile(r"^[A-Z][0-9]{6,7}$")
upi_re = re.compile(r"^[\w.-]+@[\w]+$")

# Main function to process each record
def redact_record(row):
    found_pii = False
    output = {}
    name_present = False
    email_present = False
    address_present = False
    device_present = False
    ip_present = False
    for key, value in row.items():
        # Only try to redact strings
        if not isinstance(value, str):
            output[key] = value
            continue
        val = value.strip()
        # Obvious PII detection
        if phone_re.match(val):
            found_pii = True
            output[key] = hide_phone(val)
        elif aadhar_re.match(val):
            found_pii = True
            output[key] = hide_aadhar(val)
        elif passport_re.match(val):
            found_pii = True
            output[key] = hide_passport(val)
        elif upi_re.match(val):
            found_pii = True
            output[key] = hide_upi(val)
        else:
            # "Potential" PII combos
            if key == "name" and " " in val:
                name_present = True
                output[key] = hide_name(val)
            elif key == "email" and "@" in val:
                email_present = True
                output[key] = hide_email(val)
            elif key == "address":
                address_present = True
                output[key] = hide_address(val)
            elif key == "ip_address":
                ip_present = True
                output[key] = hide_ip(val)
            elif key == "device_id":
                device_present = True
                output[key] = hide_device(val)
            else:
                output[key] = val
                
    # Mark if combinatorial (multi-field) PII present
    multi_pii = (
        (name_present and email_present) or
        (name_present and address_present) or
        (email_present and address_present) or
        (ip_present and (email_present or name_present)) or
        (device_present and (email_present or name_present))
    )
    if multi_pii:
        found_pii = True

    return output, found_pii

def main():
    if len(sys.argv) != 2:
        print("Run with: python detector.py <input_file.csv>")
        sys.exit(1)
    in_file = sys.argv[1]
    out_file = "redacted_output.csv"

    df = pd.read_csv(in_file)
    redacted_bits = []
    flags = []

    for i, r in df.iterrows():
        try:
            row_json = json.loads(r.get('data_json', '{}'))
        except Exception:
            row_json = {}
        changed, has_pii = redact_record(row_json)
        redacted_bits.append(json.dumps(changed))
        flags.append(has_pii)

    df['redacted_data_json'] = redacted_bits
    df['is_pii'] = flags
    df[['record_id', 'redacted_data_json', 'is_pii']].to_csv(out_file, index=False)
    print(f"All done! Output written to {out_file}")

if __name__ == "__main__":
    main()
