rule SuspiciousBatchFile
{
    meta:
        description = "Detects potentially suspicious batch files"
        author = "Test"
        date = "2025-01-01"
    
    strings:
        $autoexec = "autoexec.bat" ascii nocase
        $batch_header = "@echo off" ascii
        $net_command = "net user" ascii
        $suspicious_comment = "suspicious" ascii nocase
    
    condition:
        // Look for batch file indicators
        $batch_header and 
        (
            $autoexec or 
            $net_command or 
            $suspicious_comment or
            filesize < 1000 // Small batch files are often suspicious
        )
}

rule EICAR_Test
{
    meta:
        description = "Detects EICAR test string"
        author = "Test"
        date = "2025-01-01"
    
    strings:
        $eicar = "EICAR-STANDARD-ANTIVIRUS-TEST-FILE" ascii
    
    condition:
        $eicar
}

rule SuspiciousScriptPatterns
{
    meta:
        description = "Detects suspicious script patterns"
        author = "Test"
        date = "2025-01-01"
    
    strings:
        $admin_activation = "administrator /active:yes" ascii
        $auto_execution = "auto-executing" ascii nocase
    
    condition:
        any of them
}