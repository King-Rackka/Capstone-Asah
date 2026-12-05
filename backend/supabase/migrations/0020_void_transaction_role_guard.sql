-- FS-07: Perkuat validasi hak akses pembatalan transaksi.
BEGIN;

SET LOCAL search_path = public;

CREATE OR REPLACE FUNCTION public.fn_void_transaction(
    p_transaction_id uuid,
    p_actor uuid,
    p_reason_code cancel_reason_code,
    p_reason text
)
RETURNS transactions
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_tx transactions;
    v_role user_role;
    v_bearer loss_bearer;
BEGIN
    PERFORM fn_assert_active(p_actor);

    SELECT role INTO v_role
    FROM profiles
    WHERE id = p_actor;

    -- Hanya owner dan kasir yang boleh membatalkan transaksi.
    IF v_role IS NULL OR v_role NOT IN ('kasir', 'owner') THEN
        RAISE EXCEPTION
            'FORBIDDEN: hanya kasir atau owner yang bisa membatalkan transaksi'
            USING ERRCODE = 'P0001';
    END IF;

    SELECT * INTO v_tx
    FROM transactions
    WHERE id = p_transaction_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION
            'NOT_FOUND: transaksi tidak ditemukan'
            USING ERRCODE = 'P0001';
    END IF;

    IF v_tx.status NOT IN ('confirmed', 'draft') THEN
        RAISE EXCEPTION
            'VALIDATION_ERROR: transaksi sudah dibatalkan'
            USING ERRCODE = 'P0001';
    END IF;

    IF p_reason_code IS NULL
        OR p_reason IS NULL
        OR char_length(btrim(p_reason)) < 5 THEN

        RAISE EXCEPTION
            'VALIDATION_ERROR: kode alasan dan alasan minimal 5 karakter wajib diisi'
            USING ERRCODE = 'P0001';
    END IF;

    IF v_role = 'kasir'
        AND p_reason_code <> 'salah_input' THEN

        RAISE EXCEPTION
            'FORBIDDEN: kasir hanya boleh membatalkan dengan alasan salah_input'
            USING ERRCODE = 'P0001';
    END IF;

    IF v_role = 'kasir'
        AND v_tx.kasir_id IS DISTINCT FROM p_actor THEN

        RAISE EXCEPTION
            'FORBIDDEN: kasir hanya bisa membatalkan transaksi miliknya sendiri'
            USING ERRCODE = 'P0001';
    END IF;

    v_bearer := CASE
        WHEN p_reason_code = 'salah_input'
            THEN 'kasir'::loss_bearer
        ELSE 'toko'::loss_bearer
    END;

    UPDATE transactions
    SET
        status = 'cancelled',
        cancel_reason_code = p_reason_code,
        cancel_reason = p_reason,
        cancelled_by = p_actor,
        cancelled_at = now(),
        loss_amount = total,
        loss_bearer = v_bearer,
        payment_status = CASE
            WHEN payment_status = 'pending'
                THEN 'failed'::payment_status
            ELSE payment_status
        END
    WHERE id = p_transaction_id
    RETURNING * INTO v_tx;

    RETURN v_tx;
END;
$$;

REVOKE ALL ON FUNCTION public.fn_void_transaction(
    uuid,
    uuid,
    public.cancel_reason_code,
    text
) FROM PUBLIC, anon, authenticated;

GRANT EXECUTE ON FUNCTION public.fn_void_transaction(
    uuid,
    uuid,
    public.cancel_reason_code,
    text
) TO service_role;

COMMIT;