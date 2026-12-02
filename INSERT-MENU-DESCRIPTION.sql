-- Populate menu descriptions using existing recipes.
-- Match menu and recipe IDs by their numeric suffix.
-- R101-R103 prices are sourced from recipe JSON data.
-- Remaining prices are sample prices for Prototype 2.
-- Unknown allergy information remains NULL.

SET XACT_ABORT ON;

BEGIN TRANSACTION;

INSERT INTO MenuDescription (
    menuID,
    recipeID,
    menuName,
    menuPrice,
    allergyInfo
)
SELECT
    m.menuID,
    r.recipeID,
    r.recipeName,
    CASE
        WHEN r.recipeID = 'R101' THEN 23.99
        WHEN r.recipeID = 'R102' THEN 21.79
        WHEN r.recipeID = 'R103' THEN 17.24
        WHEN r.recipeID = 'R104' THEN 19.99
        WHEN r.recipeID = 'R105' THEN 6.49
        WHEN r.recipeID = 'R106' THEN 10.99
        WHEN r.recipeID = 'R107' THEN 8.49
        WHEN r.recipeID = 'R108' THEN 11.99
        WHEN r.recipeID = 'R111' THEN 12.99
        WHEN r.recipeID = 'R112' THEN 10.49
        WHEN r.recipeID = 'R113' THEN 9.49
        WHEN r.recipeID = 'R114' THEN 3.99
        WHEN r.recipeID = 'R115' THEN 5.49
        WHEN r.recipeID = 'R116' THEN 22.99
        WHEN r.recipeID = 'R117' THEN 8.49
        WHEN r.recipeID = 'R118' THEN 14.99
        WHEN r.recipeID = 'R119' THEN 8.49
        ELSE NULL
    END,
    NULL
FROM Menu AS m
INNER JOIN Recipe AS r
    ON r.recipeID = 'R' + SUBSTRING(m.menuID, 2, 7)
WHERE m.menuID IN (
    'M101', 'M102', 'M103', 'M104',
    'M105', 'M106', 'M107', 'M108',
    'M111', 'M112', 'M113', 'M114',
    'M115', 'M116', 'M117', 'M118',
    'M119'
)
AND r.recipeName IS NOT NULL
AND NOT EXISTS (
    SELECT 1
    FROM MenuDescription AS md WITH (UPDLOCK, HOLDLOCK)
    WHERE md.menuID = m.menuID
);

COMMIT TRANSACTION;

-- Verify inserted records.
SELECT
    m.menuID,
    md.recipeID,
    md.menuName,
    mc.category,
    md.menuPrice,
    m.servingSize,
    md.allergyInfo
FROM Menu AS m
INNER JOIN MenuCategory AS mc
    ON m.category = mc.id
LEFT JOIN MenuDescription AS md
    ON m.menuID = md.menuID
ORDER BY m.menuID;