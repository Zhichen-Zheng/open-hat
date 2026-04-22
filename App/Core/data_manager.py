# coding:utf-8
import pandas as pd
import sqlite3
import os
import akshare as ak
import datetime
from typing import Dict, Any, Optional
import streamlit as st
from tenacity import retry, stop_after_attempt, wait_fixed
import warnings
warnings.filterwarnings('ignore')

class StockDataManager:
    """
    数据网关层核心实现 V2 (AkShare 真实接入版)
    支持 A股 (东方财富接口) 和 港股 (港股专属接口) 的三表合并清洗。
    """

    # ── A股字段映射字典 (东方财富EMChoiice接口 → 标准引擎Key) ──
    # 基于实测 stock_profit_sheet_by_report_em 的真实列名
    A_SHARE_PROFIT_MAP = {
        'TOTAL_OPERATE_INCOME':     'operating_revenue',      # 营业总收入
        'NETPROFIT':                'net_profit',              # 净利润
        'DEDUCT_PARENT_NETPROFIT':  'core_net_profit',         # 扣非归母净利润 ★
        'TOTAL_PROFIT':             'pre_tax_profit',          # 利润总额(税前利润) ★
        'INCOME_TAX':               'income_tax_expense',      # 所得税费用 ★
        'INTEREST_EXPENSE':         'interest_expense',        # 利息支出 ★
        'FINANCE_EXPENSE':          'finance_expense',         # 财务费用(备用fallback)
    }

    A_SHARE_BALANCE_MAP = {
        'TOTAL_ASSETS':             'total_assets',            # 资产总计 ★
        'TOTAL_EQUITY':             'total_equity',            # 所有者权益合计 ★
        'TOTAL_LIABILITIES':        'total_liabilities',
        'TOTAL_CURRENT_ASSETS':     'total_current_assets',
    }

    A_SHARE_CASHFLOW_MAP = {
        'NETCASH_OPERATE':          'operating_cash_flow',     # 经营活动现金流 ★
    }

    # ── 港股字段映射字典 (长表 STD_ITEM_NAME → 标准引擎Key) ──
    HK_ITEM_MAP = {
        '营运收入':     'operating_revenue',
        '营业额':       'operating_revenue',       # 无"营运收入"时的fallback
        '除税前溢利':   'pre_tax_profit',           # ★ 税前利润
        '股东应占溢利': 'net_profit',               # 归母净利润
        '税项':         'income_tax_expense',       # 所得税
        '融资成本':     'interest_expense',         # ★ 利息/融资成本
        # 资产负债表
        '总资产':       'total_assets',
        '股本及储备':   'total_equity',             # ★ 股东权益
        '总权益':       'total_equity',
        # 现金流
        '经营业务现金净额':             'operating_cash_flow',  # ✅ 腾讯/主流港股真实科目名
        '经营产生现金':                 'operating_cash_flow',  # 备用 (税前)
        '经营活动所得现金净额':          'operating_cash_flow',  # 部分港股备用
        '经营活动产生的现金流量净额':    'operating_cash_flow',  # 部分港股备用
    }

    # 引擎必须拥有的核心字段（缺失会fallback到0或推算）
    REQUIRED_COLS = [
        'operating_revenue', 'net_profit', 'core_net_profit',
        'pre_tax_profit', 'income_tax_expense', 'interest_expense',
        'total_assets', 'total_equity', 'operating_cash_flow',
    ]

    def __init__(self, db_name="fundamental_data.db"):
        self.db_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cache")
        os.makedirs(self.db_dir, exist_ok=True)
        self.db_path = os.path.join(self.db_dir, db_name)
        self._init_sqlite()

    def _init_sqlite(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS financial_reports (
                stock_code      TEXT,
                report_date     TEXT,
                update_time     TIMESTAMP,
                operating_revenue       REAL,
                net_profit              REAL,
                core_net_profit         REAL,
                pre_tax_profit          REAL,
                income_tax_expense      REAL,
                interest_expense        REAL,
                total_assets            REAL,
                total_equity            REAL,
                operating_cash_flow     REAL,
                avg_total_assets        REAL,
                avg_total_equity        REAL,
                PRIMARY KEY (stock_code, report_date)
            )
        ''')
        conn.commit()
        conn.close()

    # 脏缓存检测：这批核心财务字段必须都存在且不全为 0，否则判定为 Mock 残留
    CORE_REQUIRED_COLS = [
        'pre_tax_profit', 'core_net_profit', 'interest_expense', 'total_equity'
    ]

    def _is_dirty_cache(self, df: pd.DataFrame) -> bool:
        """
        判断从 SQLite 读回的数据是否为脏缓存 (Mock 残留)。
        脏缓存的特征：有某条记录，但核心财务字段全部缺失或全为0。
        """
        for col in self.CORE_REQUIRED_COLS:
            if col not in df.columns:
                return True  # 列根本不存在 → 一定是旧 Schema Mock 数据
            if df[col].fillna(0).eq(0).all():
                return True  # 列存在但全为 0 → 兜底假数据
        return False

    def get_financial_reports(self, stock_code: str) -> pd.DataFrame:
        """
        公开接口：优先读 SQLite 冷缓存；
        缓存未命中 或 命中脏缓存(Mock残留) 则拉 AkShare 并覆写落盘。
        """
        conn = sqlite3.connect(self.db_path)
        try:
            df_local = pd.read_sql_query(
                "SELECT * FROM financial_reports WHERE stock_code = ? ORDER BY report_date DESC",
                conn, params=(stock_code,)
            )
        except Exception as e:
            print(f"[DataManager] SQLite 读取出错: {e}")
            df_local = pd.DataFrame()
        conn.close()

        # ── 自愈型缓存校验 ──
        needs_refresh = False
        if df_local.empty:
            print(f"[DataManager] 缓存未命中 {stock_code}，触发 AkShare 拉取...")
            needs_refresh = True
        elif self._is_dirty_cache(df_local):
            print(f"[DataManager] >>> 命中脏缓存 (Mock 残留)，强制触发 AkShare 穿透并覆写...")
            needs_refresh = True

        if needs_refresh:
            df_fresh = self._fetch_akshare_financials_with_retry(stock_code)
            if not df_fresh.empty:
                try:
                    conn = sqlite3.connect(self.db_path)
                    db_cols = [c[1] for c in conn.execute("PRAGMA table_info(financial_reports)").fetchall()]
                    df_to_write = df_fresh[[c for c in db_cols if c in df_fresh.columns]].copy()
                    # 使用 replace 策略覆写旧记录（解决脏缓存无法被 append 覆盖的问题）
                    df_to_write.to_sql("financial_reports", conn, if_exists="replace", index=False)
                    conn.close()
                    print(f"[DataManager] {stock_code} 真实财报数据成功落盘 ({len(df_fresh)} 期)。")
                except Exception as e:
                    print(f"[DataManager] 落盘时出错: {e}")
                return df_fresh.sort_values(by='report_date', ascending=False)
            else:
                print(f"[DataManager] {stock_code} AkShare 拉取失败，返回空结构。")
                return pd.DataFrame()

        print(f"[DataManager] 有效缓存命中 {stock_code} ({len(df_local)} 期数据)，零延迟返回。")
        return df_local


    @retry(stop=stop_after_attempt(3), wait=wait_fixed(2))
    def _fetch_akshare_financials_with_retry(self, stock_code: str) -> pd.DataFrame:
        """
        核心拉取引擎：自动识别 A股/港股，分别走不同清洗管道。
        """
        # 识别市场：有 . 是A股格式（如600519），纯数字且5位以内考虑港股
        is_hk = len(stock_code) <= 5 and stock_code.isdigit() and stock_code.startswith('0')

        try:
            if is_hk:
                print(f"   [API] 识别为港股，走港股三表合并管道: {stock_code}")
                return self._fetch_hk(stock_code)
            else:
                print(f"   [API] 识别为A股，走A股东方财富三表合并管道: {stock_code}")
                # 格式转换：600519 → SH600519
                symbol = self._to_em_symbol(stock_code)
                return self._fetch_ashare(symbol, stock_code)
        except Exception as e:
            print(f"   [API 错误] 拉取失败，将触发重试: {e}")
            raise e

    def _to_em_symbol(self, code: str) -> str:
        """将纯数字代码转换为东方财富格式 (SH/SZ前缀)。"""
        if code.startswith(('6', '5', '9')):
            return f"SH{code}"
        else:
            return f"SZ{code}"

    # ─────────────────────────────────────────────
    # A股清洗管道
    # ─────────────────────────────────────────────
    def _fetch_ashare(self, em_symbol: str, raw_code: str) -> pd.DataFrame:
        """拉取A股三表并合并为宽表。"""
        print(f"   [A股] 拉取利润表...")
        df_pl  = ak.stock_profit_sheet_by_report_em(symbol=em_symbol)
        print(f"   [A股] 拉取资产负债表...")
        df_bs  = ak.stock_balance_sheet_by_report_em(symbol=em_symbol)
        print(f"   [A股] 拉取现金流量表...")
        df_cf  = ak.stock_cash_flow_sheet_by_report_em(symbol=em_symbol)

        # 统一日期列
        for df in [df_pl, df_bs, df_cf]:
            df['REPORT_DATE'] = pd.to_datetime(df['REPORT_DATE']).dt.strftime('%Y-%m-%d')

        # 按 REPORT_DATE merge
        df_merged = df_pl[['REPORT_DATE'] + list(self.A_SHARE_PROFIT_MAP.keys())].merge(
            df_bs[['REPORT_DATE'] + [k for k in self.A_SHARE_BALANCE_MAP.keys() if k in df_bs.columns]],
            on='REPORT_DATE', how='inner'
        ).merge(
            df_cf[['REPORT_DATE'] + [k for k in self.A_SHARE_CASHFLOW_MAP.keys() if k in df_cf.columns]],
            on='REPORT_DATE', how='inner'
        )

        # 重命名为标准英文Key
        rename_map = {**self.A_SHARE_PROFIT_MAP, **self.A_SHARE_BALANCE_MAP, **self.A_SHARE_CASHFLOW_MAP}
        df_merged = df_merged.rename(columns=rename_map)

        return self._finalize(df_merged, raw_code)

    # ─────────────────────────────────────────────
    # 港股清洗管道
    # ─────────────────────────────────────────────
    def _fetch_hk(self, stock_code: str) -> pd.DataFrame:
        """拉取港股三表（长表格式），pivot 后合并。"""
        frames = {}
        for table_name in ['利润表', '资产负债表', '现金流量表']:
            try:
                print(f"   [港股] 拉取 {table_name}...")
                df = ak.stock_financial_hk_report_em(
                    stock=stock_code, symbol=table_name, indicator='年度'
                )
                # pivot: REPORT_DATE × STD_ITEM_NAME → AMOUNT
                df['REPORT_DATE'] = pd.to_datetime(df['REPORT_DATE']).dt.strftime('%Y-%m-%d')
                df_pivot = df.pivot_table(
                    index='REPORT_DATE', columns='STD_ITEM_NAME', values='AMOUNT', aggfunc='first'
                ).reset_index()
                frames[table_name] = df_pivot
            except Exception as e:
                print(f"   ⚠️ [港股] {table_name} 拉取失败: {e}")
                frames[table_name] = pd.DataFrame()

        # 合并三表
        base = frames.get('利润表', pd.DataFrame())
        for tname in ['资产负债表', '现金流量表']:
            other = frames.get(tname, pd.DataFrame())
            if not other.empty and not base.empty:
                base = base.merge(other, on='REPORT_DATE', how='outer')
            elif not other.empty:
                base = other

        if base.empty:
            return pd.DataFrame()

        # 映射港股中文科目 → 标准英文Key
        df_std = pd.DataFrame({'REPORT_DATE': base['REPORT_DATE']})
        for cn_name, en_key in self.HK_ITEM_MAP.items():
            if cn_name in base.columns and en_key not in df_std.columns:
                df_std[en_key] = base[cn_name]

        return self._finalize(df_std, stock_code)

    # ─────────────────────────────────────────────
    # 通用收尾处理（两个管道共用）
    # ─────────────────────────────────────────────
    def _finalize(self, df: pd.DataFrame, stock_code: str) -> pd.DataFrame:
        """
        字段兜底、时序计算、类型转换。
        保证输出 DataFrame 100% 包含引擎所需的所有列。
        """
        # 1. 扣非净利润兜底：缺失则用归母净利润代替
        if 'core_net_profit' not in df.columns or df.get('core_net_profit', pd.Series([None])).isnull().all():
            if 'net_profit' in df.columns:
                df['core_net_profit'] = df['net_profit']
                print("   [Fallback] core_net_profit → net_profit 平滑降级。")

        # 2. 利息支出兜底：缺失则用财务费用代替
        if 'interest_expense' not in df.columns or df['interest_expense'].isnull().all():
            if 'finance_expense' in df.columns:
                df['interest_expense'] = df['finance_expense'].abs()
                print("   [Fallback] interest_expense → finance_expense 平滑降级。")
            else:
                print("   ⚠️ [Fallback] interest_expense 完全缺失，置为 0。")
                df['interest_expense'] = 0.0

        # 3. 强制兜底：数值化并保留 NaN (严格杜绝无脑填 0)
        for col in self.REQUIRED_COLS:
            if col not in df.columns:
                print(f"   ⚠️ [Fallback] 字段 '{col}' 完全缺失，保留为 NaN (遵循宪章)。")
                import numpy as np
                df[col] = np.nan
            else:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        # 4. 时序排序（降序，最新在前）
        df = df.sort_values('REPORT_DATE', ascending=False).reset_index(drop=True)

        # 5. 期初+期末均值计算 (shift(1) 因为降序，所以用 shift(-1) 取"上一期")
        df['avg_total_assets'] = (df['total_assets'] + df['total_assets'].shift(-1)) / 2
        df['avg_total_equity'] = (df['total_equity'] + df['total_equity'].shift(-1)) / 2
        # 最旧一期没有上期数据，用自身代替
        df['avg_total_assets'] = df['avg_total_assets'].fillna(df['total_assets'])
        df['avg_total_equity'] = df['avg_total_equity'].fillna(df['total_equity'])

        # 6. 添加元信息
        df['stock_code'] = stock_code
        df['report_date'] = df['REPORT_DATE']
        df['update_time'] = datetime.datetime.now()

        return df

    def get_industry_benchmark(self, stock_code: str, strictness_factor: float = 1.0) -> Dict[str, float]:
        """
        [Phase 2 预留] 行业基准统计接口。
        目前返回静态行业均值，未来由市场扫描网关替换。
        """
        return {
            "strictness_factor": strictness_factor,
            "operating_margin_mean": 0.15,
            "operating_margin_std": 0.05,
            "operating_margin_p50": 0.14,
            "operating_margin_p75": 0.18,
            "asset_turnover_mean": 0.40,
            "asset_turnover_std": 0.10,
            "asset_turnover_p50": 0.38,
            "asset_turnover_p75": 0.45,
            "equity_multiplier_mean": 2.5,
            "equity_multiplier_std": 0.5,
            "equity_multiplier_p50": 2.4,
            "equity_multiplier_p75": 2.8,
        }


# ─── 本地测试入口 ───
if __name__ == "__main__":
    dm = StockDataManager()

    print("\n" + "="*50)
    print("[TEST 1] A股茅台 600519")
    print("="*50)
    df_a = dm.get_financial_reports("600519")
    if not df_a.empty:
        key_cols = ['report_date', 'operating_revenue', 'net_profit', 'core_net_profit',
                    'pre_tax_profit', 'interest_expense', 'total_assets', 'total_equity', 'operating_cash_flow']
        print(df_a[[c for c in key_cols if c in df_a.columns]].head(4).to_string())
    else:
        print("❌ 获取失败")

    print("\n" + "="*50)
    print("[TEST 2] 港股腾讯 00700")
    print("="*50)
    df_hk = dm.get_financial_reports("00700")
    if not df_hk.empty:
        key_cols = ['report_date', 'operating_revenue', 'net_profit', 'core_net_profit',
                    'pre_tax_profit', 'interest_expense', 'total_assets', 'total_equity', 'operating_cash_flow']
        print(df_hk[[c for c in key_cols if c in df_hk.columns]].head(4).to_string())
    else:
        print("❌ 获取失败")
