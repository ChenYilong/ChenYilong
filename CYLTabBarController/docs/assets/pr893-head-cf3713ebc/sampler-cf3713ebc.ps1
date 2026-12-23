# CPU sampler: one line every 5 s into cpu-sampler-cf3713ebc.txt. usage: powershell -NoProfile -File sampler.ps1 <out file>
# Needs no installation. Total CPU comes from GetSystemTimes (exact between two samples), per-process CPU from the
# change of the kernel+user CPU time of every process (one NtQuerySystemInformation call) (processes that start and end inside one 5 s interval are not seen).
param([string]$Out = '<LOGS>\r37\cpu-sampler-cf3713ebc.txt')
Add-Type -Namespace Cyl -Name Sys -MemberDefinition (at)'
[System.Runtime.InteropServices.DllImport("kernel32.dll")] public static extern bool GetSystemTimes(out long idle, out long kernel, out long user);
[System.Runtime.InteropServices.DllImport("ntdll.dll")] static extern int NtQuerySystemInformation(int cls, System.IntPtr buf, int len, out int ret);
[System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential)] struct MS { public uint len; public uint load; public ulong totPhys; public ulong availPhys; public ulong totPage; public ulong availPage; public ulong totVirt; public ulong availVirt; }
[System.Runtime.InteropServices.DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx(ref MS m);
public static long FreeMB() { MS m = new MS(); m.len = 64; GlobalMemoryStatusEx(ref m); return (long)(m.availPhys / 1048576); }
// one native call: pid -> (name, kernel+user seconds) for every process
public static System.Collections.Generic.Dictionary<int, System.Tuple<string, double>> Procs() {
  var d = new System.Collections.Generic.Dictionary<int, System.Tuple<string, double>>();
  int size = 1 << 20, ret = 0; System.IntPtr buf = System.IntPtr.Zero; int st = unchecked((int)0xC0000004);
  while (st == unchecked((int)0xC0000004)) { if (buf != System.IntPtr.Zero) System.Runtime.InteropServices.Marshal.FreeHGlobal(buf); buf = System.Runtime.InteropServices.Marshal.AllocHGlobal(size); st = NtQuerySystemInformation(5, buf, size, out ret); if (st == unchecked((int)0xC0000004)) size = ret + 65536; }
  if (st == 0) { long off = 0; while (true) {
    System.IntPtr p = new System.IntPtr(buf.ToInt64() + off);
    long user = System.Runtime.InteropServices.Marshal.ReadInt64(p, 40), kern = System.Runtime.InteropServices.Marshal.ReadInt64(p, 48);
    int nlen = System.Runtime.InteropServices.Marshal.ReadInt16(p, 56); System.IntPtr nb = System.Runtime.InteropServices.Marshal.ReadIntPtr(p, 64);
    int pid = (int)System.Runtime.InteropServices.Marshal.ReadInt64(p, 80);
    string name = nb == System.IntPtr.Zero ? (pid == 0 ? "Idle" : "System") : System.Runtime.InteropServices.Marshal.PtrToStringUni(nb, nlen / 2);
    if (name.EndsWith(".exe", System.StringComparison.OrdinalIgnoreCase)) name = name.Substring(0, name.Length - 4);
    d[pid] = System.Tuple.Create(name, (user + kern) / 1e7);
    int next = System.Runtime.InteropServices.Marshal.ReadInt32(p, 0); if (next == 0) break; off += next; } }
  System.Runtime.InteropServices.Marshal.FreeHGlobal(buf);
  return d; }
'(at)
$ncpu = [Environment]::ProcessorCount
$enc = New-Object System.Text.UTF8Encoding($false)
function Add-Line([string]$s) { [System.IO.File]::AppendAllText($Out, $s + "`r`n", $enc) }
function Get-Procs { [Cyl.Sys]::Procs() }
if (-not (Test-Path $Out)) {
    Add-Line ("# cpu-sampler-cf3713ebc: one line every 5 s; host time is ISO with the zone; host has $ncpu logical processors")
    Add-Line '# cpu = total host CPU percent over the interval since the previous line (100 = all logical processors busy) = 100 * (1 - idle / (kernel + user)) from GetSystemTimes'
    Add-Line '# top5 = the five busiest processes as name:percent, percent of TOTAL host CPU = 100 * (change of the process CPU seconds) / (interval seconds * logical processors), processes of the same name summed; the Idle process is not counted'
    Add-Line '# freeMB = free physical memory in MB; emu = percent of total host CPU used by qemu-system-x86_64 (all instances summed, same unit as top5); dt = seconds since the previous line; me = percent of this sampler (powershell, same unit)'
    Add-Line '# a line starting with GAP says the sampler was not running between the two times (restart or a pause longer than 7 s)'
} else {
    $last = (Get-Content $Out -Tail 1)
    if ($last -match '^(\d{4}-\d\d-\d\dT[\d:.]+[+-]\d\d:\d\d)') {
        $lt = [DateTimeOffset]::Parse($Matches[1]); $now = [DateTimeOffset]::Now
        if (($now - $lt).TotalSeconds -gt 7) { Add-Line ('GAP from ' + $lt.ToString('yyyy-MM-ddTHH:mm:sszzz') + ' to ' + $now.ToString('yyyy-MM-ddTHH:mm:sszzz') + ' (sampler restarted)') }
    }
}
$i = 0; $k = 0; $u = 0; [void][Cyl.Sys]::GetSystemTimes([ref]$i, [ref]$k, [ref]$u)
$prev = Get-Procs; $t0 = [DateTimeOffset]::Now; $next = $t0.AddSeconds(5)
$myId = $PID
while ($true) {
    $wait = ($next - [DateTimeOffset]::Now).TotalMilliseconds
    if ($wait -gt 0) { Start-Sleep -Milliseconds ([int]$wait) }
    try {
        $now = [DateTimeOffset]::Now; $dt = ($now - $t0).TotalSeconds
        $i2 = 0; $k2 = 0; $u2 = 0; [void][Cyl.Sys]::GetSystemTimes([ref]$i2, [ref]$k2, [ref]$u2)
        $tot = ($k2 - $k) + ($u2 - $u); $idl = $i2 - $i
        $cpu = if ($tot -gt 0) { 100.0 * (1.0 - $idl / $tot) } else { 0 }
        $cur = Get-Procs
        $by = (at){}
        foreach ($id in $cur.Keys) {
            $c = $cur[$id]; $p0 = 0.0
            if ($id -ne 0 -and $prev.ContainsKey($id) -and $prev[$id].Item1 -eq $c.Item1) { $p0 = $prev[$id].Item2 }
            $d = $c.Item2 - $p0
            if ($id -ne 0 -and $d -gt 0) { if ($by.ContainsKey($c.Item1)) { $by[$c.Item1] += $d } else { $by[$c.Item1] = $d } }
        }
        $me = 0.0; if ($cur.ContainsKey($myId) -and $prev.ContainsKey($myId)) { $me = 100.0 * ($cur[$myId].Item2 - $prev[$myId].Item2) / ($dt * $ncpu) }
        $emu = 0.0; if ($by.ContainsKey('qemu-system-x86_64')) { $emu = 100.0 * $by['qemu-system-x86_64'] / ($dt * $ncpu) }
        $top = ($by.GetEnumerator() | Where-Object { $_.Key -ne 'Idle' } | Sort-Object Value -Descending | Select-Object -First 5 | ForEach-Object { '{0}:{1:N1}' -f $_.Key, (100.0 * $_.Value / ($dt * $ncpu)) }) -join ','
        $free = [Cyl.Sys]::FreeMB()
        Add-Line ('{0} cpu={1:N1} top5={2} freeMB={3} emu={4:N1} dt={5:N1} me={6:N1}' -f $now.ToString('yyyy-MM-ddTHH:mm:ss.fffzzz'), $cpu, $top, $free, $emu, $dt, $me)
        $prev = $cur; $i = $i2; $k = $k2; $u = $u2; $t0 = $now
    } catch {
        Add-Line ('# sampler error (the next line follows): ' + $_.Exception.Message.Replace("`n", ' '))
    }
    $next = $next.AddSeconds(5)
    if ($next -lt [DateTimeOffset]::Now) { $next = [DateTimeOffset]::Now.AddSeconds(5) }
}
