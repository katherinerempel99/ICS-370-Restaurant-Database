-- Allow phone numbers to be stored as strings.
ALTER TABLE InquiryDescription
ALTER COLUMN phoneNumber VARCHAR(20) NOT NULL;