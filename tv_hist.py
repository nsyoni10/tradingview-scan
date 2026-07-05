# -*- coding: utf-8 -*-
# tv_hist.py — רמות של תקופה שהסתיימה, ישירות מ-TradingView דרך tvdatafeed (בלי Yahoo).
# מחזיר את הגבוה/נמוך/סגירה של: אתמול (יומי), שבוע-שעבר (שבועי), חודש-שעבר (חודשי).
#
# הלוגיקה מונעת-תאריך: לוקחים את הבר האחרון שהתקופה שלו כבר *הסתיימה* (לא הנוכחית שבתהליך).
# "אתמול" נמדד בשעון US Eastern (זה שוק אמריקאי).
import warnings, logging, time, datetime as dt
warnings.filterwarnings('ignore')
logging.disable(logging.WARNING)
from tvDatafeed import TvDatafeed, Interval

_tv = None


def _client():
    global _tv
    if _tv is None:
        _tv = TvDatafeed()          # בלי login — unauthorized_user_token
    return _tv


def _hist(tv, **kw):
    """get_hist עם סגירת ה-websocket אחרי כל קריאה + retry.
    הספרייה tvDatafeed פותחת websocket חדש בכל get_hist ולא סוגרת אף פעם —
    החיבורים הדלופים ממוטטים את ה-DNS של התהליך אחרי ~15-25 קריאות (getaddrinfo failed)."""
    last_err = None
    for attempt in range(3):
        try:
            df = tv.get_hist(**kw)
            if df is not None and len(df):
                return df
        except Exception as e:
            last_err = e
        finally:
            try:
                tv.ws.close()       # סוגר את החיבור שהספרייה משאירה פתוח
            except Exception:
                pass
        time.sleep(2)               # לפני ניסיון חוזר (גם כשהספרייה בלעה שגיאה והחזירה None)
    if last_err:
        raise last_err
    return None


def _et_today():
    """התאריך של היום בשעון US Eastern (קיץ EDT = UTC-4)."""
    return (dt.datetime.utcnow() - dt.timedelta(hours=4)).date()


def _last_completed(df, is_current):
    """הבר האחרון שהתקופה שלו הסתיימה. is_current(bar_date)->bool מסמן את התקופה הנוכחית (בתהליך)."""
    if df is None or len(df) == 0:
        return None
    for i in range(len(df) - 1, -1, -1):
        if not is_current(df.index[i].date()):
            return df.iloc[i]
    return None


def prev_levels(symbol, exchange):
    """מחזיר dict עם רמות תקופה-קודמת (חלקי אם משהו נכשל):
       y_high/y_low/y_close (אתמול), w_high/w_low (שבוע-שעבר), m_high/m_low (חודש-שעבר)."""
    tv = _client()
    today = _et_today()
    out = {}

    # יומי — אתמול = הבר האחרון שתאריכו לפני היום
    try:
        d = _hist(tv, symbol=symbol, exchange=exchange, interval=Interval.in_daily, n_bars=8)
        yb = _last_completed(d, lambda x: x >= today)
        if yb is not None:
            out['y_high'], out['y_low'], out['y_close'] = float(yb['high']), float(yb['low']), float(yb['close'])
    except Exception as e:
        print(f"  tv_hist daily {symbol}: ERR {e}")

    # שבועי — שבוע-שעבר = הבר האחרון שהשבוע שלו לפני השבוע הנוכחי
    try:
        cur_w = today.isocalendar()[:2]
        w = _hist(tv, symbol=symbol, exchange=exchange, interval=Interval.in_weekly, n_bars=8)
        wb = _last_completed(w, lambda x: x.isocalendar()[:2] >= cur_w)
        if wb is not None:
            out['w_high'], out['w_low'] = float(wb['high']), float(wb['low'])
    except Exception as e:
        print(f"  tv_hist weekly {symbol}: ERR {e}")

    # חודשי — חודש-שעבר = הבר האחרון שהחודש שלו לפני החודש הנוכחי
    try:
        cur_m = (today.year, today.month)
        m = _hist(tv, symbol=symbol, exchange=exchange, interval=Interval.in_monthly, n_bars=8)
        mb = _last_completed(m, lambda x: (x.year, x.month) >= cur_m)
        if mb is not None:
            out['m_high'], out['m_low'] = float(mb['high']), float(mb['low'])
    except Exception as e:
        print(f"  tv_hist monthly {symbol}: ERR {e}")

    return out
