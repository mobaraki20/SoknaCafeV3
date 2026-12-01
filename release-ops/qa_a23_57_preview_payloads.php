<?php
declare(strict_types=1);
// Only synthetic read-only fixture; no real database, agent pairing, or physical printer.
if(PHP_SAPI!=='cli'||getenv('GITHUB_ACTIONS')!=='true'||$argc!==4)exit(2);
require $argv[1].'/src/Domain/Printing/PrintException.php';
require $argv[1].'/src/Domain/Printing/PrintTemplatePackageService.php';
use Sokna\Local\Domain\Printing\PrintTemplatePackageService;
final class ReadOnlyStatement extends PDOStatement {
    private mixed $value=null;
    public function __construct(private Closure $resolver){}
    public function execute(?array $params=null):bool {$this->value=($this->resolver)($params??[]);return true;}
    public function fetch(int $mode=PDO::FETCH_DEFAULT,int $cursorOrientation=PDO::FETCH_ORI_NEXT,int $cursorOffset=0):mixed{return $this->value;}
    public function fetchColumn(int $column=0):mixed{return $this->value;}
}
final class SyntheticDatabase extends PDO {
    public function __construct(public string $venue){}
    public function prepare(string $query,array $options=[]):PDOStatement|false{
        if(!str_starts_with($query,'SELECT '))throw new RuntimeException('Unexpected write');
        return new ReadOnlyStatement(function(array $args)use($query){
            if(str_contains($query,'FROM settings')){if($args!==['cafe.name'])throw new RuntimeException('Unknown setting');return $this->venue;}
            if(str_contains($query,'FROM print_template_packages')){
                $kind=match($args[0]??null){1=>'customer',2=>'preparation',default=>throw new RuntimeException('Unknown fixture package')};
                return ['id'=>$args[0],'document_kind'=>$kind,'template_key'=>'qa-'.$kind,'display_name'=>'قالب آزمایشی','version'=>'1.0.0','description'=>'','template_json'=>json_encode(['base_font_size'=>23])];
            }
            if(str_contains($query,'FROM print_destinations'))return ['destination_type'=>$args[0]==='prep'?'preparation':'customer','agent_id'=>1,'paper_width_mm'=>80,'printable_width_mm'=>72,'label'=>'مقصد آزمایشی'];
            if(str_contains($query,'FROM print_agents'))return ['id'=>1,'name'=>'عامل آزمایشی','bridge_protocol_version'=>1,'bridge_port'=>12345,'bridge_pairing_id'=>'fixture-only','bridge_origin'=>'','last_heartbeat_at'=>'2026-12-01 00:00:00'];
            throw new RuntimeException('Unrecognized query');
        });
    }
    public function query(string $query,?int $fetchMode=null,mixed ...$fetchModeArgs):PDOStatement|false{$s=$this->prepare($query);$s->execute();return $s;}
}
function need(bool $v,string $why):void{if(!$v)throw new RuntimeException($why);}
$mode=$argv[2];$rows=[];$actor=['id'=>1,'role'=>'admin'];
foreach(['configured'=>'کافه آزمایشی ساحل','default'=>''] as $label=>$venue)foreach([1=>'customer',2=>'preparation'] as $id=>$kind)foreach(['png','pdf'] as $format){
    $db=new SyntheticDatabase($venue);$svc=new PrintTemplatePackageService($db);$dest=$kind==='customer'?'receipt':'prep';
    $stored=$svc->preview($id,$dest,$actor,$format);
    $draft=$svc->previewDraft($id,['version'=>'1.0.1','template'=>['base_font_size'=>26,'header_title'=>'عنوان انتخابی قالب']],$dest,$actor,$format);
    $a=json_decode($stored['preview']['payload_json'],true,32,JSON_THROW_ON_ERROR);
    $b=json_decode($draft['preview']['payload_json'],true,32,JSON_THROW_ON_ERROR);
    $expected=$venue!==''?$venue:'مجموعه';need($a['title']===$expected,'saved title');
    need(($b['title']??null)===($mode==='candidate'?$expected:null),'draft title');
    need($b['template']['base_font_size']===26,'template');
    $a['template']=$b['template']; // same validated draft template on the saved payload as reference
    // Normalize only the fixture timestamp; leave every business field and title untouched.
    foreach(['created_at'] as $k){if(array_key_exists($k,$a))$a[$k]='2026-12-01T00:00:00Z';if(array_key_exists($k,$b))$b[$k]='2026-12-01T00:00:00Z';}
    $rows[]=['id'=>$label.'-'.$kind.'-'.$format,'format'=>$format,'expected_title'=>$expected,'draft'=>$b,'reference'=>$a,'profile'=>['paper_width_mm'=>$draft['preview']['paper_width_mm'],'printable_width_mm'=>$draft['preview']['printable_width_mm'],'dpi'=>$draft['preview']['dpi']]];
}
file_put_contents($argv[3],json_encode($rows,JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR));
