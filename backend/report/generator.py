import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.pdfgen import canvas
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter
from datetime import datetime
import os

class ReportGenerator:
    def __init__(self, output_dir="reports"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def generate_analysis_report(self, metrics, yard_data, gate_data, flow_data, 
                                  filters=None, report_format="pdf"):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if report_format == "excel":
            return self._generate_excel_report(metrics, yard_data, gate_data, flow_data, filters, timestamp)
        else:
            return self._generate_pdf_report(metrics, yard_data, gate_data, flow_data, filters, timestamp)
    
    def _generate_pdf_report(self, metrics, yard_data, gate_data, flow_data, filters, timestamp):
        filename = f"{self.output_dir}/集装箱码头分析报告_{timestamp}.pdf"
        
        doc = SimpleDocTemplate(filename, pagesize=A4)
        elements = []
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=20,
            alignment=1,
            spaceAfter=30
        )
        
        elements.append(Paragraph("集装箱码头运营数据分析报告", title_style))
        elements.append(Spacer(1, 20))
        
        elements.append(Paragraph(f"生成时间：{datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}", styles['Normal']))
        
        if filters:
            filter_text = "筛选条件："
            if filters.get("terminal"):
                filter_text += f"码头={filters['terminal']} "
            if filters.get("route"):
                filter_text += f"航线={filters['route']} "
            if filters.get("start_time"):
                filter_text += f"开始时间={filters['start_time']} "
            if filters.get("end_time"):
                filter_text += f"结束时间={filters['end_time']}"
            elements.append(Paragraph(filter_text, styles['Normal']))
        
        elements.append(Spacer(1, 30))
        elements.append(Paragraph("一、核心指标概览", styles['Heading2']))
        elements.append(Spacer(1, 10))
        
        metrics_data = [
            ["指标名称", "数值"],
            ["集装箱总数", str(metrics.get("total_containers", "N/A"))],
            ["事件总数", str(metrics.get("total_events", "N/A"))],
            ["平均堆场停留时长(小时)", f"{metrics.get('avg_yard_stay_hours', 0):.2f}"],
            ["平均闸口通行时间(秒)", f"{metrics.get('avg_gate_pass_seconds', 0):.2f}"]
        ]
        
        metrics_table = Table(metrics_data, colWidths=[3*inch, 2*inch])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e3a5f')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 12),
            ('BOTTOMPADDING', (0,0), (-1,0), 12),
            ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#f8f9fa')),
            ('GRID', (0,0), (-1,-1), 1, colors.black)
        ]))
        elements.append(metrics_table)
        
        if yard_data and len(yard_data) > 0:
            elements.append(Spacer(1, 20))
            elements.append(Paragraph("二、堆场停留分析", styles['Heading2']))
            elements.append(Spacer(1, 10))
            
            yard_table_data = [["堆场位置", "码头", "平均停留(小时)", "最大停留(小时)", "最小停留(小时)", "集装箱数"]]
            for row in yard_data[:10]:
                yard_table_data.append([
                    str(row.get("yard_location", "")),
                    str(row.get("terminal", "")),
                    f"{row.get('avg_stay_hours', 0):.2f}",
                    f"{row.get('max_stay_hours', 0):.2f}",
                    f"{row.get('min_stay_hours', 0):.2f}",
                    str(row.get("container_count", 0))
                ])
            
            yard_table = Table(yard_table_data, colWidths=[1.2*inch, 0.8*inch, 1*inch, 1*inch, 1*inch, 0.8*inch])
            yard_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2c5282')),
                ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE', (0,0), (-1,-1), 8),
                ('GRID', (0,0), (-1,-1), 0.5, colors.black)
            ]))
            elements.append(yard_table)
        
        if gate_data and len(gate_data) > 0:
            elements.append(Spacer(1, 20))
            elements.append(Paragraph("三、闸口通行效率", styles['Heading2']))
            elements.append(Spacer(1, 10))
            
            gate_table_data = [["闸口位置", "类型", "平均通行(秒)", "最大通行(秒)", "最小通行(秒)", "通行次数"]]
            for row in gate_data[:10]:
                gate_table_data.append([
                    str(row.get("location", "")),
                    str(row.get("gate_type", "")),
                    f"{row.get('avg_pass_seconds', 0):.2f}",
                    f"{row.get('max_pass_seconds', 0):.2f}",
                    f"{row.get('min_pass_seconds', 0):.2f}",
                    str(row.get("pass_count", 0))
                ])
            
            gate_table = Table(gate_table_data, colWidths=[1.2*inch, 0.8*inch, 1*inch, 1*inch, 1*inch, 0.8*inch])
            gate_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2c5282')),
                ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE', (0,0), (-1,-1), 8),
                ('GRID', (0,0), (-1,-1), 0.5, colors.black)
            ]))
            elements.append(gate_table)
        
        doc.build(elements)
        return filename
    
    def _auto_adjust_columns(self, worksheet, max_width=50):
        for column in worksheet.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            
            for cell in column:
                try:
                    if cell.value:
                        cell_length = max(
                            len(str(cell.value)),
                            len(str(cell.value).encode('gbk'))
                        )
                        if cell_length > max_length:
                            max_length = cell_length
                except:
                    pass
            
            adjusted_width = min(max_length + 4, max_width)
            worksheet.column_dimensions[column_letter].width = adjusted_width
            
            for cell in column:
                cell.alignment = Alignment(
                    wrap_text=True,
                    vertical='center',
                    horizontal='left'
                )
        
        for row in worksheet.iter_rows():
            for cell in row:
                cell.alignment = Alignment(
                    wrap_text=True,
                    vertical='center',
                    horizontal='left'
                )
    
    def _set_header_style(self, worksheet):
        header_font = Font(bold=True, color="FFFFFF")
        header_alignment = Alignment(horizontal='center', vertical='center')
        
        for cell in worksheet[1]:
            cell.font = header_font
            cell.alignment = header_alignment
    
    def _generate_excel_report(self, metrics, yard_data, gate_data, flow_data, filters, timestamp):
        filename = f"{self.output_dir}/集装箱码头分析报告_{timestamp}.xlsx"
        writer = pd.ExcelWriter(filename, engine='openpyxl')
        
        metrics_df = pd.DataFrame({
            "指标名称": ["集装箱总数", "事件总数", "平均堆场停留时长(小时)", "平均闸口通行时间(秒)"],
            "数值": [
                str(metrics.get("total_containers", "N/A")),
                str(metrics.get("total_events", "N/A")),
                f"{metrics.get('avg_yard_stay_hours', 0):.2f}",
                f"{metrics.get('avg_gate_pass_seconds', 0):.2f}"
            ]
        })
        metrics_df.to_excel(writer, sheet_name='核心指标', index=False)
        
        if yard_data:
            yard_df = pd.DataFrame(yard_data)
            yard_df.columns = [str(col) for col in yard_df.columns]
            yard_df = yard_df.applymap(lambda x: str(x) if x is not None else '')
            yard_df.to_excel(writer, sheet_name='堆场停留分析', index=False)
        
        if gate_data:
            gate_df = pd.DataFrame(gate_data)
            gate_df.columns = [str(col) for col in gate_df.columns]
            gate_df = gate_df.applymap(lambda x: str(x) if x is not None else '')
            gate_df.to_excel(writer, sheet_name='闸口效率分析', index=False)
        
        if flow_data:
            flow_df = pd.DataFrame(flow_data)
            flow_df.columns = [str(col) for col in flow_df.columns]
            flow_df = flow_df.applymap(lambda x: str(x) if x is not None else '')
            flow_df.to_excel(writer, sheet_name='流转链路分析', index=False)
        
        filter_info = pd.DataFrame({
            "筛选条件": ["码头", "航线", "开始时间", "结束时间"],
            "值": [
                filters.get("terminal", "全部") if filters.get("terminal") else "全部",
                filters.get("route", "全部") if filters.get("route") else "全部",
                filters.get("start_time", "未设置") if filters.get("start_time") else "未设置",
                filters.get("end_time", "未设置") if filters.get("end_time") else "未设置"
            ]
        })
        filter_info.to_excel(writer, sheet_name='筛选条件', index=False)
        
        for sheet_name in writer.book.sheetnames:
            worksheet = writer.book[sheet_name]
            self._auto_adjust_columns(worksheet)
            self._set_header_style(worksheet)
            worksheet.row_dimensions[1].height = 25
        
        writer.close()
        return filename