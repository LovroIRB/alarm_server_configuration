import pandas as pd
import xml.etree.ElementTree as ET
from xml.dom import minidom


def generate_dataframe(excel_file, sheet_name):

    df = pd.read_excel(excel_file, sheet_name=sheet_name, header=0)

    df_melted = df.melt(id_vars=['Subsystem', 'Variable'], value_name='Suffix')
    df_melted["System"] = sheet_name

    df_tidy = df_melted[df_melted['Suffix'].notna()][["System", "Subsystem", "Variable", "Suffix"]]
    df_tidy.loc[df_tidy["Variable"].notna(), "PVname"] = df_tidy["System"].str.cat(
        [df_tidy["Subsystem"], df_tidy["Variable"], df_tidy["Suffix"]], sep=":")
    df_tidy.loc[df_tidy["Variable"].isna(), "PVname"] = df_tidy["System"].str.cat(
        [df_tidy["Subsystem"], df_tidy["Suffix"]], sep=":")
    return df_tidy


def xlsx_to_dataframe(filename):
    df = pd.DataFrame()
    for subsystem in ["1SD", "1SS", "1LE", "1C", "1HE", "1SM"]:
        df = pd.concat([df, generate_dataframe(filename, subsystem)], ignore_index=True)
    return df

def generate_tree(df, name):
    tree = ET.Element("config", name=name)
    
    count_variables = 0
    count_subsystems = 0
    count_system = 0

    systems = df["System"].unique()
    for system in systems:
        df_system = df[df["System"] == system]
        system_node = ET.SubElement(tree, "component", name=system)
        subsystems = df_system["Subsystem"].unique()
        for subsystem in subsystems:
            ET.SubElement(system_node, "component", name=subsystem)
            count_subsystems += 1
        count_system += 1

    print(f"Generated nodes for {count_subsystems} subsystems in {count_system} systems.")
    return tree


def add_alarm(row, node, description = f"", enabled = "true", latching = "true", annunciating = "false"):                    
    pv_node = ET.SubElement(node, "pv", name=row["PVname"])
                        
    d = ET.SubElement(pv_node, "description")
    d.text = description
    e = ET.SubElement(pv_node, "enabled")
    e.text = enabled
    l = ET.SubElement(pv_node, "latching")
    l.text = latching                 
    a = ET.SubElement(pv_node, "annunciating")
    a.text = annunciating


def generate_alarms(df, alarm_server_name,
                    suffixes_over_all = ["_diff", "Get:OK", "Put:OK"],
                    variable_suffix_pairs = [("Pressure", "Get")]):
    tree = generate_tree(df, alarm_server_name)
    system_nodes = tree.findall("component")
    count = 0

    for system_node in system_nodes:
        system = system_node.get('name')
        df_system = df[df["System"] == system]
        subsystem_nodes = system_node.findall("component")
        system_count = 0

        for subsystem_node in subsystem_nodes:
            subsystem = subsystem_node.get('name')
            df_subsystem = df_system[df_system["Subsystem"] == subsystem]

            for variable_suffix_pair in variable_suffix_pairs:
                df_pair = df_subsystem[(df_subsystem["Variable"] == variable_suffix_pair[0]) & (df_subsystem["Suffix"] == variable_suffix_pair[1])]

                for index, row in df_pair.iterrows():     
                    add_alarm(row, subsystem_node, description = f"", enabled = "true", latching = "true", annunciating = "true")
                    system_count += 1

            for suffix in suffixes_over_all:
                df_suffix = df_subsystem[df_subsystem["Suffix"] == suffix]

                for index, row in df_suffix.iterrows():     
                    add_alarm(row, subsystem_node, description = f"", enabled = "true", latching = "true", annunciating = "false")
                    system_count += 1
    
        print(f"Generated {system_count} {system} alarms")
        count += system_count

    print(f"Generated {count} TOTAL alarms")
    return tree


def tree_to_xml(tree, output_xml):
    xml_str = ET.tostring(tree, encoding='utf-8')
    pretty_xml = minidom.parseString(xml_str).toprettyxml(indent="  ")

    with open(output_xml, "w") as f:
        f.write(pretty_xml)

    print(f"Success! Printed alarms in {output_xml}")


def rawPVsXlsx(df, output_file):
    with pd.ExcelWriter(output_file, engine="xlsxwriter") as writer:
        df.to_excel(writer, sheet_name="Main", index=False, startrow=1, header=False)
        workbook = writer.book
        worksheet = writer.sheets["Main"]

        bold_fmt = workbook.add_format({'bold': True})
        for col_num, value in enumerate(df.columns.values):
            worksheet.write(0, col_num, value, bold_fmt)

        worksheet.autofilter(0, 0, len(df), len(df.columns) - 1)
        worksheet.autofit()


############################# MAIN ##################################

# Translate human-centric xslx to  pandas dataframe
df = xlsx_to_dataframe("PVsTable.xlsx")

# Create raw list xlsx of all PVs
rawPVsXlsx(df, "PVsRaw.xlsx")

# Create an element tree of all desired alarms
tree = generate_alarms(df, "TDT1")

# Create an xml for phoebus alarm server from element tree
tree_to_xml(tree, 'alarm_server_TDT1.xml')

#####################################################################