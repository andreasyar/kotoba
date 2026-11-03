-- Visible /b/ board for local docker development (runs after 01-import.sh).

CALL sp_boards_add(
    'b',
    'Random',
    'Dev board — feel free to post.',
    30,
    0,
    'Anonymous',
    1,
    0,
    0,
    0,
    0,
    0,
    0,
    0,
    'once',
    1,
    1
);

-- Common image types (upload_handler id 1 = thumb_default_handler).
CALL sp_upload_types_add('jpg', 'jpg', 1, 1, NULL);
CALL sp_upload_types_add('jpeg', 'jpg', 1, 1, NULL);
CALL sp_upload_types_add('png', 'png', 1, 1, NULL);
CALL sp_upload_types_add('gif', 'gif', 1, 1, NULL);

SET @board_id = (SELECT id FROM boards WHERE name = 'b');

INSERT INTO board_upload_types (board, upload_type)
SELECT @board_id, id FROM upload_types
WHERE extension IN ('jpg', 'jpeg', 'png', 'gif');
