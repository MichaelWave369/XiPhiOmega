// ΦInfinitum R0.1: bounded, exact common-radical experiment.
// No external dependencies. Binary coordinates, polynomial arithmetic over F2.
#[derive(Clone, Debug)]
struct Q { c: bool, l: u64, edges: Vec<(usize,usize)> }
impl Q {
    fn eval(&self, x:u64)->bool {
        self.c ^ ((self.l & x).count_ones()%2 != 0) ^
        self.edges.iter().fold(false, |a,&(i,j)| a ^ ((x>>i&1==1)&&(x>>j&1==1)))
    }
    fn polar(&self,n:usize)->Vec<u64> {
        let mut rows=vec![0;n];
        for &(i,j) in &self.edges {rows[i]^=1<<j; rows[j]^=1<<i;}
        rows
    }
}
fn basis(rows:&[u64],n:usize)->(Vec<u64>,Vec<usize>) {
    let mut a=rows.to_vec(); let mut p=Vec::new();
    for j in 0..n {
        let k=p.len();
        if let Some(i)=(k..a.len()).find(|&i| a[i]>>j&1==1) {
            a.swap(k,i); let pivot=a[k];
            for i in 0..a.len() {if i!=k && a[i]>>j&1==1 {a[i]^=pivot;}}
            p.push(j);
        }
    }
    a.truncate(p.len()); (a,p)
}
fn kernel(rows:&[u64],n:usize)->Vec<u64> {
    let (a,p)=basis(rows,n);
    (0..n).filter(|j|!p.contains(j)).map(|j|{
        let mut v=1<<j;
        for (i,&k) in p.iter().enumerate() {if a[i]>>j&1==1 {v|=1<<k;}}
        v
    }).collect()
}
fn combine(b:&[u64], mask:u64)->u64 {
    b.iter().enumerate().fold(0,|a,(i,&v)| if mask>>i&1==1 {a^v} else {a})
}
fn solve_linear(rows:&[u64],rhs:u64,n:usize)->Option<u64> {
    let aug:Vec<_>=rows.iter().enumerate().map(|(i,&r)|r|((rhs>>i&1)<<n)).collect();
    let (a,p)=basis(&aug,n+1);
    if p.contains(&n) {return None;}
    Some(p.iter().enumerate().fold(0,|x,(i,&j)|x|((a[i]>>n&1)<<j)))
}
#[derive(Debug)]
struct ResultCore {d:usize,r:usize,k:usize,s:usize,residual_count:u64,count:u64,witness:Option<u64>}
fn reduce(n:usize,q:&[Q],max_core:usize)->Result<ResultCore,&'static str> {
    if n>60 || q.len()>60 || max_core>20 {return Err("input/budget limit");}
    let valid=(1u64<<n)-1;
    if q.iter().any(|f|f.l & !valid!=0 || f.edges.iter().any(|&(i,j)|i>=j||j>=n)) {
        return Err("invalid polynomial");
    }
    let polar:Vec<_>=q.iter().flat_map(|f|f.polar(n)).collect();
    let radical=kernel(&polar,n); let d=radical.len();
    let mut span=radical.clone(); let mut core=vec![];
    for j in 0..n {
        let mut trial=span.clone(); trial.push(1<<j);
        if basis(&trial,n).1.len()>span.len(){span=trial;core.push(1<<j);}
    }
    let k=core.len();
    if k>max_core {return Err("core enumeration budget exceeded");}
    let l:Vec<u64>=q.iter().map(|f| radical.iter().enumerate().fold(0,|acc,(j,&z)|acc|(((f.eval(z)^f.c) as u64)<<j))).collect();
    let r=basis(&l,d).1.len();
    let lt:Vec<u64>=(0..d).map(|j|l.iter().enumerate().fold(0,|a,(i,&v)|a|((v>>j&1)<<i))).collect();
    let checks=kernel(&lt,q.len()); let s=checks.len();
    let mut residual_count=0; let mut witness=None;
    for mask in 0..(1u64<<k) {
        let u=combine(&core,mask);
        let rhs=q.iter().enumerate().fold(0,|a,(i,f)|a|((f.eval(u) as u64)<<i));
        if checks.iter().any(|&c|(c&rhs).count_ones()%2==1){continue;}
        residual_count+=1;
        if witness.is_none() {
            let z=solve_linear(&l,rhs,d).ok_or("inconsistent compatibility")?;
            let x=u^combine(&radical,z);
            if q.iter().any(|f|f.eval(x)){return Err("witness verification failed");}
            witness=Some(x);
        }
    }
    Ok(ResultCore{d,r,k,s,residual_count,count:residual_count*(1u64<<(d-r)),witness})
}
fn example()->Vec<Q> {vec![
    Q{c:false,l:4,edges:vec![(0,1)]},
    Q{c:true,l:3,edges:vec![(0,1)]}
]}
// Bounded experimental batch protocol: one ASCII case per line.
// n m followed by m polynomials, each c linear_mask edge_count (i j)*.
// Output: d r k s residual_count count witness (or "-").
// A refusal aborts the batch; callers must discard incomplete output.
fn parse_case(line:&str)->Result<(usize,Vec<Q>), &'static str> {
    let mut words=line.split_ascii_whitespace();
    fn next(w:&mut std::str::SplitAsciiWhitespace<'_>)->Result<u64,&'static str>{
        w.next().ok_or("missing token")?.parse().map_err(|_|"invalid token")
    }
    let n=next(&mut words)?;
    let m=next(&mut words)?;
    if n>60 || m>60 {return Err("input limit");}
    let mut q=Vec::new();
    for _ in 0..m {
        let c=next(&mut words)?; let l=next(&mut words)?; let len=next(&mut words)?;
        if c>1 || len>1770 || l>>n!=0 {return Err("invalid polynomial");}
        let mut edges=Vec::new();
        let mut previous=None;
        for _ in 0..len {
            let i=next(&mut words)?; let j=next(&mut words)?;
            if i>=j || j>=n || previous.is_some_and(|p|p>=(i,j)) {return Err("noncanonical edge");}
            previous=Some((i,j)); edges.push((i as usize,j as usize));
        }
        q.push(Q{c:c==1,l,edges});
    }
    if words.next().is_some(){return Err("extra token");}
    Ok((n as usize,q))
}
fn batch()->Result<(), &'static str>{
    use std::io::Read;
    const MAX_BYTES:u64=1_048_576;
    let mut input=String::new();
    std::io::stdin().lock().take(MAX_BYTES+1).read_to_string(&mut input).map_err(|_|"invalid input")?;
    if input.len() as u64>MAX_BYTES || !input.is_ascii(){return Err("input byte limit or encoding");}
    let mut budget=1u64<<22;
    let mut output=String::new();
    for (case,line) in input.lines().enumerate() {
        if case>=4096 {return Err("case limit");}
        let (n,q)=parse_case(line)?;
        if budget==0{return Err("batch budget exhausted");}
        let cap=(63-budget.leading_zeros() as usize).min(20);
        let a=reduce(n,&q,cap)?;
        budget-=1u64<<a.k;
        use std::fmt::Write;
        writeln!(output,"{} {} {} {} {} {} {}",a.d,a.r,a.k,a.s,a.residual_count,a.count,a.witness.map_or("-".into(),|v|v.to_string())).map_err(|_|"output error")?;
    }
    print!("{output}");
    Ok(())
}
fn main(){
    let args:Vec<_>=std::env::args().skip(1).collect();
    if args==["--batch"] {
        if let Err(e)=batch(){eprintln!("REFUSED: {e}");std::process::exit(2);}
    } else if args.is_empty() {
        let a=reduce(4,&example(),20).expect("example");
        println!("d={} r={} k={} s={} residual={} total={} witness={:?}",a.d,a.r,a.k,a.s,a.residual_count,a.count,a.witness);
    } else {eprintln!("usage: infinitum [--batch]");std::process::exit(2);}
}
#[cfg(test)]
mod tests {
    use super::*;
    fn oracle(n:usize,q:&[Q])->u64 {(0..1u64<<n).filter(|&x|q.iter().all(|f|!f.eval(x))).count() as u64}
    fn check(n:usize,q:&[Q]){
        let a=reduce(n,q,20).unwrap();
        assert_eq!(a.count,oracle(n,q));
        assert_eq!(a.d+a.k,n);assert_eq!(a.r+a.s,q.len());
        assert_eq!(a.count,a.residual_count*(1u64<<(a.d-a.r)));
        assert_eq!(a.witness.is_some(),a.count>0);
        if let Some(x)=a.witness{assert!(q.iter().all(|f|!f.eval(x)));}
    }
    #[test] fn worked_example(){let a=reduce(4,&example(),20).unwrap();assert_eq!((a.d,a.r,a.k,a.s,a.count),(2,1,2,1,6));check(4,&example());}
    #[test] fn all_affine(){check(4,&[Q{c:true,l:3,edges:vec![]}]);}
    #[test] fn inconsistent(){check(3,&[Q{c:true,l:0,edges:vec![]}]);}
    #[test] fn empty_system(){check(5,&[]);}
    #[test] fn no_variables(){check(0,&[]);check(0,&[Q{c:true,l:0,edges:vec![]}]);}
    #[test] fn budget(){assert!(reduce(4,&example(),1).is_err());}
    #[test] fn invalid_input(){assert!(reduce(2,&[Q{c:false,l:0,edges:vec![(0,3)]}],20).is_err());}
    #[test] fn exhaustive_single_polynomials(){
        for mask in 0..128 {let e=[(0,1),(0,2),(1,2)];check(3,&[Q{c:mask&1!=0,l:(mask>>1)&7,edges:e.iter().enumerate().filter_map(|(i,&p)|if mask>>(4+i)&1==1{Some(p)}else{None}).collect()}]);}
    }
    #[test] fn large_affine_shell(){
        let a=reduce(60,&example(),20).unwrap();
        assert_eq!((a.d,a.r,a.k,a.s,a.count),(58,1,2,1,3*(1u64<<57)));
    }
    #[test] fn parser_refusal(){
        for line in ["61 0","2 1 2 0 0","2 1 0 4 0","2 1 0 0 1 1 0","2 1 0 0 2 0 1 0 1","0 0 1","2 1 0"]{
            assert!(parse_case(line).is_err(),"{line}");
        }
    }
    #[test] fn deterministic_random_systems(){
        let mut seed=369u64;
        fn next(s:&mut u64)->u64{*s^=*s<<13;*s^=*s>>7;*s^=*s<<17;*s}
        for i in 0..1000 {
            let n=1+i%8;let m=i%7;
            let q:Vec<_>=(0..m).map(|_|{
                let c=next(&mut seed)&1!=0;let l=next(&mut seed)&((1<<n)-1);
                let mut edges=vec![];for a in 0..n{for b in a+1..n{if next(&mut seed)&1==1{edges.push((a,b));}}}
                Q{c,l,edges}
            }).collect();
            check(n,&q);
        }
    }
}
